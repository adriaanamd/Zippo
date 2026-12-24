"""Internal HTTP API exposed by core-api for mobility-api and worker."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core_api.modules.admin.infrastructure import (
    SqlAlchemyFeatureFlagRepository,
    load_active_config_payload,
)
from core_api.modules.cash.infrastructure.models import CodCollectionORM, RiderCashBalanceORM
from core_api.modules.catalog.infrastructure.models import ProductORM, VendorORM
from core_api.modules.catalog.infrastructure.repositories import (
    SqlAlchemyProductRepository,
    SqlAlchemyVendorRepository,
)
from core_api.modules.identity.infrastructure.models import UserORM, UserRoleORM
from core_api.modules.orders.domain.state_machine import OrderStatus
from core_api.modules.orders.infrastructure.models import OrderEventORM, OrderORM
from zippo_shared.domain.enums import NotificationChannel, UserRole
from zippo_shared.domain.value_objects import uuid7
from zippo_shared.infrastructure.messaging import (
    NotificationEnqueueClient,
    PostgresJobQueueAdapter,
    SqlAlchemyNotificationRepository,
    StubNotificationSender,
)
from zippo_shared.infrastructure.system_clock import SystemClock, Uuid7Generator
from zippo_shared.internal_auth import require_internal_service_key

router = APIRouter(
    prefix="/internal/v1",
    tags=["internal-core"],
    dependencies=[Depends(require_internal_service_key)],
)


async def _internal_session(request: Request):
    session_factory = request.app.state.session_factory
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


class IdListBody(BaseModel):
    ids: list[UUID] = Field(default_factory=list)


class OrderIdListBody(BaseModel):
    order_ids: list[UUID] = Field(default_factory=list)


class DispatchTransitionBody(BaseModel):
    target_status: str
    actor_id: UUID | None = None
    reason: str = ""


class EnqueueNotificationBody(BaseModel):
    user_id: UUID
    channel: str
    template: str
    payload: dict[str, Any] = Field(default_factory=dict)
    dedupe_key: str | None = None


def _serialize_vendor(v) -> dict[str, Any]:
    return {
        "id": str(v.id),
        "owner_user_id": str(v.owner_user_id),
        "shop_name": v.shop_name,
        "description": v.description,
        "area": v.area,
        "address_line": v.address_line,
        "lat": v.point.lat,
        "lng": v.point.lng,
        "hourly_capacity": v.hourly_capacity,
        "is_local": v.is_local,
        "is_open": v.is_open,
        "approval_status": v.approval_status.value,
        "reliability_score": v.reliability_score,
        "logo_url": v.logo_url,
        "hours": [
            {
                "weekday": h.weekday,
                "open_time": h.open_time.isoformat(),
                "close_time": h.close_time.isoformat(),
                "is_closed": h.is_closed,
            }
            for h in v.hours
        ],
    }


def _serialize_product(p) -> dict[str, Any]:
    return {
        "id": str(p.id),
        "vendor_id": str(p.vendor_id),
        "category_name": p.category_name,
        "name": p.name,
        "description": p.description,
        "price_centavos": p.price.centavos,
        "lead_time_minutes": p.lead_time_minutes,
        "stock_qty": p.stock_qty,
        "tier": p.tier.value,
        "is_food": p.is_food,
        "allergen_info": p.allergen_info,
        "occasion_tags": list(p.occasion_tags),
        "recipient_tags": list(p.recipient_tags),
        "style_tags": list(p.style_tags),
        "image_url": p.image_url,
        "is_active": p.is_active,
        "impression_count": p.impression_count,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


def _serialize_order(o: OrderORM) -> dict[str, Any]:
    return {
        "id": str(o.id),
        "order_code": o.order_code,
        "status": o.status,
        "buyer_id": str(o.buyer_id),
        "vendor_id": str(o.vendor_id),
        "product_id": str(o.product_id),
        "quantity": o.quantity,
        "total_centavos": o.total_centavos,
        "delivery_fee_centavos": o.delivery_fee_centavos,
        "prepay_fee_centavos": o.prepay_fee_centavos,
        "payer_mode": o.payer_mode,
        "recipient_name": o.recipient_name,
        "recipient_address": o.recipient_address,
        "recipient_lat": o.recipient_lat,
        "recipient_lng": o.recipient_lng,
        "prepay_address": o.prepay_address,
        "prepay_lat": o.prepay_lat,
        "prepay_lng": o.prepay_lng,
        "delivery_notes": o.delivery_notes,
        "is_surprise": o.is_surprise,
        "hide_sender_name": o.hide_sender_name,
        "gift_message": o.gift_message,
        "window_start": o.window_start.isoformat(),
        "window_end": o.window_end.isoformat(),
        "created_at": o.created_at.isoformat(),
    }


@router.get("/config/active")
async def get_active_config(
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    version, payload = await load_active_config_payload(session)
    return {"version": version, "config": payload}


@router.get("/feature-flags")
async def list_feature_flags(
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    flags = await SqlAlchemyFeatureFlagRepository(session).list_all()
    return {
        "flags": [{"key": f.key, "enabled": f.enabled, "payload": f.payload} for f in flags]
    }


@router.get("/catalog/products")
async def list_active_products(
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    products = await SqlAlchemyProductRepository(session).list_active()
    return {"products": [_serialize_product(p) for p in products]}


@router.get("/catalog/vendors")
async def list_approved_vendors(
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    vendors = await SqlAlchemyVendorRepository(session).list_approved()
    return {"vendors": [_serialize_vendor(v) for v in vendors]}


@router.post("/catalog/products/impressions")
async def increment_product_impressions(
    body: IdListBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    if body.ids:
        await SqlAlchemyProductRepository(session).increment_impressions(body.ids)
    return {"incremented": len(body.ids)}


@router.post("/catalog/products/batch")
async def batch_products(
    body: IdListBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    if not body.ids:
        return {"products": []}
    rows = (
        (await session.execute(select(ProductORM).where(ProductORM.id.in_(body.ids))))
        .scalars()
        .all()
    )
    return {
        "products": [
            {
                "id": str(p.id),
                "vendor_id": str(p.vendor_id),
                "name": p.name,
                "category_name": p.category_name,
                "price_centavos": p.price_centavos,
                "image_url": p.image_url,
            }
            for p in rows
        ]
    }


@router.post("/catalog/vendors/batch")
async def batch_vendors(
    body: IdListBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    if not body.ids:
        return {"vendors": []}
    rows = (
        (await session.execute(select(VendorORM).where(VendorORM.id.in_(body.ids))))
        .scalars()
        .all()
    )
    return {
        "vendors": [
            {
                "id": str(v.id),
                "owner_user_id": str(v.owner_user_id),
                "shop_name": v.shop_name,
                "area": v.area,
                "address_line": v.address_line,
                "lat": v.lat,
                "lng": v.lng,
            }
            for v in rows
        ]
    }


@router.get("/users/ops-recipient")
async def get_ops_recipient(
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    uid = (
        await session.execute(
            select(UserRoleORM.user_id)
            .where(UserRoleORM.role.in_([UserRole.OPS_ADMIN.value, UserRole.SUPER_ADMIN.value]))
            .limit(1)
        )
    ).scalar_one_or_none()
    return {"user_id": str(uid) if uid else None}


@router.get("/users/{user_id}")
async def get_user(
    user_id: UUID,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    user = await session.get(UserORM, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
    }


@router.post("/users/batch")
async def batch_users(
    body: IdListBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    if not body.ids:
        return {"users": []}
    rows = (
        (await session.execute(select(UserORM).where(UserORM.id.in_(body.ids)))).scalars().all()
    )
    return {
        "users": [
            {"id": str(u.id), "email": u.email, "full_name": u.full_name, "phone": u.phone}
            for u in rows
        ]
    }


@router.get("/cash/rider-balances/{rider_id}")
async def get_rider_balance(
    rider_id: UUID,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    row = await session.get(RiderCashBalanceORM, rider_id)
    return {
        "rider_id": str(rider_id),
        "balance_centavos": row.balance_centavos if row else 0,
        "carry_cap_centavos": row.carry_cap_centavos if row else 500_000,
    }


@router.get("/cash/over-cap-riders")
async def get_over_cap_riders(
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    rows = (
        (
            await session.execute(
                select(RiderCashBalanceORM.rider_id).where(
                    RiderCashBalanceORM.balance_centavos >= RiderCashBalanceORM.carry_cap_centavos
                )
            )
        )
        .scalars()
        .all()
    )
    return {"rider_ids": [str(rid) for rid in rows]}


@router.post("/cash/collected-order-ids")
async def get_collected_order_ids(
    body: OrderIdListBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    if not body.order_ids:
        return {"order_ids": []}
    rows = (
        (
            await session.execute(
                select(CodCollectionORM.order_id).where(
                    CodCollectionORM.order_id.in_(body.order_ids)
                )
            )
        )
        .scalars()
        .all()
    )
    return {"order_ids": [str(oid) for oid in rows]}


@router.post("/cash/waived-order-ids")
async def get_waived_order_ids(
    body: OrderIdListBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    if not body.order_ids:
        return {"order_ids": []}
    rows = (
        (
            await session.execute(
                select(CodCollectionORM.order_id).where(
                    CodCollectionORM.order_id.in_(body.order_ids),
                    CodCollectionORM.fee_waived.is_(True),
                )
            )
        )
        .scalars()
        .all()
    )
    return {"order_ids": [str(oid) for oid in rows]}


@router.get("/orders/awaiting-rider")
async def list_orders_awaiting_rider(
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    rows = (
        (
            await session.execute(
                select(OrderORM).where(
                    OrderORM.status.in_(
                        [OrderStatus.READY.value, OrderStatus.NEEDS_DISPATCH.value]
                    )
                )
            )
        )
        .scalars()
        .all()
    )
    return {"orders": [_serialize_order(o) for o in rows]}


@router.get("/orders/{order_id}/summary")
async def get_order_summary(
    order_id: UUID,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    order = await session.get(OrderORM, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    vendor = await session.get(VendorORM, order.vendor_id)
    data = _serialize_order(order)
    data["vendor_lat"] = vendor.lat if vendor is not None else 14.835
    data["vendor_lng"] = vendor.lng if vendor is not None else 120.283
    return data


@router.post("/orders/batch")
async def batch_orders(
    body: IdListBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    if not body.ids:
        return {"orders": []}
    rows = (
        (await session.execute(select(OrderORM).where(OrderORM.id.in_(body.ids)))).scalars().all()
    )
    return {"orders": [_serialize_order(o) for o in rows]}


@router.post("/orders/{order_id}/dispatch-transition")
async def dispatch_transition_order(
    order_id: UUID,
    body: DispatchTransitionBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    order = await session.get(OrderORM, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    prev = order.status
    order.status = body.target_status
    session.add(
        OrderEventORM(
            id=uuid7(),
            order_id=order.id,
            from_status=prev,
            to_status=body.target_status,
            actor_id=body.actor_id,
            reason=body.reason,
            created_at=datetime.now(UTC),
        )
    )
    await session.flush()
    return {"order_id": str(order.id), "status": order.status}


@router.post("/orders/expire-vendor-pending")
async def expire_vendor_pending(
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, int]:
    now = datetime.now(UTC)
    stale_orders = (
        (
            await session.execute(
                select(OrderORM).where(
                    OrderORM.status == OrderStatus.AWAITING_VENDOR.value,
                    OrderORM.vendor_accept_deadline.is_not(None),
                    OrderORM.vendor_accept_deadline <= now,
                )
            )
        )
        .scalars()
        .all()
    )
    notifier = NotificationEnqueueClient(
        repo=SqlAlchemyNotificationRepository(session),
        sender=StubNotificationSender(),
        jobs=PostgresJobQueueAdapter(session),
        clock=SystemClock(),
        ids=Uuid7Generator(),
    )
    expired = 0
    for order_row in stale_orders:
        order_row.status = OrderStatus.CANCELLED.value
        session.add(
            OrderEventORM(
                id=uuid7(),
                order_id=order_row.id,
                from_status=OrderStatus.AWAITING_VENDOR.value,
                to_status=OrderStatus.CANCELLED.value,
                actor_id=None,
                reason="Auto-expired: vendor acceptance window elapsed",
                created_at=now,
            )
        )
        product_row = await session.get(ProductORM, order_row.product_id)
        if product_row is not None:
            product_row.stock_qty += order_row.quantity
        await notifier.enqueue_notification_job(
            user_id=order_row.buyer_id,
            channel=NotificationChannel.PUSH,
            template="order.vendor_expired",
            payload={
                "order_id": str(order_row.id),
                "order_code": order_row.order_code,
                "reason": "Vendor did not accept within the acceptance window",
            },
            dedupe_key=f"vendor_expired:{order_row.id}",
        )
        expired += 1
    if stale_orders:
        await session.flush()
    return {"expired_vendor_orders": expired}


@router.post("/notifications/enqueue", status_code=202)
async def enqueue_notification(
    body: EnqueueNotificationBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    notifier = NotificationEnqueueClient(
        repo=SqlAlchemyNotificationRepository(session),
        sender=StubNotificationSender(),
        jobs=PostgresJobQueueAdapter(session),
        clock=SystemClock(),
        ids=Uuid7Generator(),
    )
    job = await notifier.enqueue_notification_job(
        user_id=body.user_id,
        channel=NotificationChannel(body.channel),
        template=body.template,
        payload=body.payload,
        dedupe_key=body.dedupe_key,
    )
    return {"job_id": str(job.id), "status": job.status}

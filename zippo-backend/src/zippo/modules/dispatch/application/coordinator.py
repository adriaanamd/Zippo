"""Automated dispatch coordination: M3 offer assignment, expiry cascade, and late-risk sweep."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from zippo.modules.cash.infrastructure.models import RiderCashBalanceORM
from zippo.modules.catalog.infrastructure.models import ProductORM, VendorORM
from zippo.modules.dispatch.application.use_cases import DispatchService
from zippo.modules.dispatch.domain.models import AssignmentStatus, DispatchOffer, OfferStatus
from zippo.modules.dispatch.infrastructure.models import DeliveryAssignmentORM, DispatchOfferORM
from zippo.modules.identity.domain.models import UserRole
from zippo.modules.identity.infrastructure.models import UserRoleORM
from zippo.modules.notifications.application import NotificationService
from zippo.modules.notifications.domain import NotificationChannel
from zippo.modules.orders.domain.state_machine import OrderStatus
from zippo.modules.orders.infrastructure.models import OrderEventORM, OrderORM
from zippo.shared.domain.value_objects import GeoPoint, uuid7


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


async def over_cap_rider_ids(session: AsyncSession) -> set[UUID]:
    """Return rider IDs whose held COD cash has reached or exceeded carry cap (FR-PAY-06)."""
    rows = (
        (
            await session.execute(
                select(RiderCashBalanceORM).where(
                    RiderCashBalanceORM.balance_centavos >= RiderCashBalanceORM.carry_cap_centavos
                )
            )
        )
        .scalars()
        .all()
    )
    return {r.rider_id for r in rows}


async def _escalate_order_to_ops(
    session: AsyncSession,
    order_row: OrderORM,
    *,
    reason: str,
    now: datetime,
) -> None:
    if order_row.status == OrderStatus.READY.value:
        order_row.status = OrderStatus.NEEDS_DISPATCH.value
        session.add(
            OrderEventORM(
                id=uuid7(),
                order_id=order_row.id,
                from_status=OrderStatus.READY.value,
                to_status=OrderStatus.NEEDS_DISPATCH.value,
                actor_id=None,
                reason=reason,
                created_at=now,
            )
        )
        await session.flush()


async def auto_dispatch_ready_order(
    session: AsyncSession,
    dispatch_service: DispatchService,
    order_id: UUID,
) -> DispatchOffer | None:
    """Rank online feasible riders via M3 and send an offer, or escalate to ops."""
    order_row = await session.get(OrderORM, order_id)
    if order_row is None:
        return None
    if order_row.status not in {OrderStatus.READY.value, OrderStatus.NEEDS_DISPATCH.value}:
        return None

    vendor_row = await session.get(VendorORM, order_row.vendor_id)
    vendor_pt = (
        GeoPoint(lat=vendor_row.lat, lng=vendor_row.lng)
        if vendor_row is not None
        else GeoPoint(lat=14.835, lng=120.283)
    )
    prepay_pt = (
        GeoPoint(lat=order_row.prepay_lat, lng=order_row.prepay_lng)
        if order_row.payer_mode == "buyer_prepay"
        and order_row.prepay_lat is not None
        and order_row.prepay_lng is not None
        else None
    )
    excluded = await over_cap_rider_ids(session)
    offer = await dispatch_service.auto_dispatch_order(
        order_id=order_row.id,
        vendor_point=vendor_pt,
        dropoff_point=GeoPoint(lat=order_row.recipient_lat, lng=order_row.recipient_lng),
        window_start=_utc(order_row.window_start),
        window_end=_utc(order_row.window_end),
        prepay_cash_point=prepay_pt,
        excluded_rider_ids=excluded,
    )
    if offer is None:
        await _escalate_order_to_ops(
            session,
            order_row,
            reason="No feasible online rider available; escalated to ops",
            now=datetime.now(UTC),
        )
    return offer


async def candidate_fallback_riders_for_order(
    session: AsyncSession,
    dispatch_service: DispatchService,
    order_id: UUID,
) -> list[UUID]:
    """Return remaining ranked feasible rider IDs for an order (excluding over-cap/prior)."""
    order_row = await session.get(OrderORM, order_id)
    if order_row is None:
        return []
    vendor_row = await session.get(VendorORM, order_row.vendor_id)
    vendor_pt = (
        GeoPoint(lat=vendor_row.lat, lng=vendor_row.lng)
        if vendor_row is not None
        else GeoPoint(lat=14.835, lng=120.283)
    )
    prepay_pt = (
        GeoPoint(lat=order_row.prepay_lat, lng=order_row.prepay_lng)
        if order_row.payer_mode == "buyer_prepay"
        and order_row.prepay_lat is not None
        and order_row.prepay_lng is not None
        else None
    )
    excluded = await over_cap_rider_ids(session)
    return await dispatch_service.rank_candidate_riders_for_order(
        order_id=order_row.id,
        vendor_point=vendor_pt,
        dropoff_point=GeoPoint(lat=order_row.recipient_lat, lng=order_row.recipient_lng),
        window_start=_utc(order_row.window_start),
        window_end=_utc(order_row.window_end),
        prepay_cash_point=prepay_pt,
        excluded_rider_ids=excluded,
    )


async def expire_unaccepted_vendor_orders(
    session: AsyncSession,
    *,
    now: datetime,
    notifier: NotificationService | None = None,
) -> int:
    """FR-VEN-03: auto-expire awaiting_vendor orders past acceptance deadline and restore stock."""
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
    expired_orders = 0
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
        expired_orders += 1
        if notifier is not None:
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
    if stale_orders:
        await session.flush()
    return expired_orders


async def run_dispatch_and_late_risk_sweep(
    session: AsyncSession,
    dispatch_service: DispatchService,
    notifier: NotificationService | None = None,
) -> dict[str, int]:
    """Expire timed-out dispatch offers, auto-expire vendor orders, and run 60s late-risk check."""
    now = datetime.now(UTC)
    expired_vendor_orders = await expire_unaccepted_vendor_orders(
        session, now=now, notifier=notifier
    )
    expired_count = 0
    cascaded_count = 0
    late_warnings = 0

    stale_offers = (
        (
            await session.execute(
                select(DispatchOfferORM).where(
                    DispatchOfferORM.status == OfferStatus.PENDING.value,
                    DispatchOfferORM.expires_at <= now,
                )
            )
        )
        .scalars()
        .all()
    )
    affected_order_ids: list[UUID] = []
    for offer in stale_offers:
        offer.status = OfferStatus.EXPIRED.value
        offer.responded_at = now
        expired_count += 1
        if offer.order_id not in affected_order_ids:
            affected_order_ids.append(offer.order_id)
    if stale_offers:
        await session.flush()

    for oid in affected_order_ids:
        sent = await auto_dispatch_ready_order(session, dispatch_service, oid)
        if sent is not None:
            cascaded_count += 1

    # Late-risk monitor for active in-flight orders
    active_assignments = (
        (
            await session.execute(
                select(DeliveryAssignmentORM).where(
                    DeliveryAssignmentORM.status == AssignmentStatus.ACTIVE.value
                )
            )
        )
        .scalars()
        .all()
    )
    ops_user_id: UUID | None = None
    if notifier is not None and active_assignments:
        ops_user_id = (
            await session.execute(
                select(UserRoleORM.user_id)
                .where(
                    UserRoleORM.role.in_([UserRole.OPS_ADMIN.value, UserRole.SUPER_ADMIN.value])
                )
                .limit(1)
            )
        ).scalar_one_or_none()

    for assignment in active_assignments:
        order_row = await session.get(OrderORM, assignment.order_id)
        if order_row is None or order_row.status not in {
            OrderStatus.RIDER_ASSIGNED.value,
            OrderStatus.PICKED_UP.value,
        }:
            continue
        alert = await dispatch_service.evaluate_late_risk(
            order_id=order_row.id,
            rider_id=assignment.rider_id,
            dropoff_point=GeoPoint(lat=order_row.recipient_lat, lng=order_row.recipient_lng),
            window_end=_utc(order_row.window_end),
        )
        if alert is not None:
            late_warnings += 1
            if notifier is not None and ops_user_id is not None:
                await notifier.enqueue_notification_job(
                    user_id=ops_user_id,
                    channel=NotificationChannel.PUSH,
                    template="dispatch.late_warning",
                    payload={
                        "order_id": str(order_row.id),
                        "order_code": order_row.order_code,
                        "rider_id": str(assignment.rider_id),
                        "slack_seconds": alert.slack_seconds,
                    },
                    dedupe_key=f"late_warning:{order_row.id}",
                )

    return {
        "expired_vendor_orders": expired_vendor_orders,
        "expired_offers": expired_count,
        "cascaded_offers": cascaded_count,
        "late_warnings": late_warnings,
    }

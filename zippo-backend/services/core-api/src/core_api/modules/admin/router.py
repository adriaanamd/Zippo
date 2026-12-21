"""FastAPI inbound HTTP adapter for /v1/admin/* operations console (PRD 7.7)."""

from __future__ import annotations

import math
from datetime import UTC, datetime
from statistics import median
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core_api.modules.admin.application import AdminService
from core_api.modules.admin.infrastructure import (
    SqlAlchemyAuditLogRepository,
    SqlAlchemyConfigVersionRepository,
    SqlAlchemyFeatureFlagRepository,
    load_active_config_payload,
)
from core_api.modules.cash.domain.models import assert_buyer_cod_limit
from core_api.modules.cash.infrastructure.models import (
    BuyerCodStrikeORM,
    CodCollectionORM,
    RiderCashBalanceORM,
)
from core_api.modules.cash.infrastructure.repositories import (
    SqlAlchemyCashRemittanceRepository,
    SqlAlchemyLedgerRepository,
    SqlAlchemyVendorPayoutRepository,
)
from core_api.modules.cash.presentation.router import get_cash_service
from core_api.modules.catalog.infrastructure.models import (
    ProductORM,
    VendorDocumentORM,
    VendorMemberORM,
    VendorORM,
)
from core_api.modules.catalog.infrastructure.repositories import (
    SqlAlchemyProductRepository,
    SqlAlchemyVendorDocumentRepository,
    SqlAlchemyVendorRepository,
)
from core_api.mobility_adapter import (
    HttpDispatchAdapter,
    HttpRiderRepository,
    get_mobility_client,
)
from zippo_shared.domain.enums import UserRole
from core_api.modules.identity.infrastructure.models import UserORM, UserRoleORM
from zippo_shared.auth import (
    AuthPrincipal,
    get_db_session,
    require_roles,
)
from zippo_shared.clients import MobilityHttpClient
from zippo_shared.infrastructure.messaging import NotificationEnqueueClient as NotificationService
from zippo_shared.domain.enums import NotificationChannel, NotificationStatus
from zippo_shared.infrastructure.messaging import (
    NotificationORM,
    PostgresJobQueueAdapter,
    SqlAlchemyNotificationRepository,
    StubNotificationSender,
)
from core_api.modules.orders.domain.state_machine import OrderStatus
from core_api.modules.orders.infrastructure.models import OrderEventORM, OrderORM
from core_api.modules.orders.infrastructure.repositories import SqlAlchemyOrderRepository
from zippo_shared.domain.exceptions import ForbiddenError, NotFoundError, ValidationError
from zippo_shared.domain.value_objects import Money, uuid7
from zippo_shared.infrastructure.system_clock import SystemClock, Uuid7Generator

router = APIRouter(prefix="/v1/admin", tags=["admin"])


def _utc_datetime(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _union_seconds(intervals: list[tuple[datetime, datetime]]) -> float:
    if not intervals:
        return 0.0
    ordered = sorted(intervals)
    total = 0.0
    start, end = ordered[0]
    for next_start, next_end in ordered[1:]:
        if next_start <= end:
            end = max(end, next_end)
        else:
            total += (end - start).total_seconds()
            start, end = next_start, next_end
    return total + (end - start).total_seconds()


async def get_admin_performance_metrics(
    session: AsyncSession,
    mobility_client: MobilityHttpClient | None = None,
) -> dict[str, object]:
    """Compute the recommendation and operations guardrails from core + mobility API data."""
    snapshot = (
        await mobility_client.get_intelligence_metrics_snapshot()
        if mobility_client is not None
        else {"requests": [], "runs": [], "items": []}
    )
    requests = snapshot.get("requests", [])
    request_by_id = {UUID(str(row["id"])): row for row in requests}
    runs = snapshot.get("runs", [])
    run_by_id = {UUID(str(row["id"])): row for row in runs}
    items = snapshot.get("items", [])
    orders = (await session.execute(select(OrderORM))).scalars().all()

    converted_requests = {
        row.gift_request_id
        for row in orders
        if row.gift_request_id in request_by_id
    }
    recommendation_sessions = len(requests)
    conversion_rate = (
        len(converted_requests) / recommendation_sessions if recommendation_sessions else 0.0
    )

    top_three_sessions = {
        str(row["run_id"]) for row in items if int(row["rank"]) <= 3
    }
    clicked_top_three_sessions = {
        str(row["run_id"]) for row in items if int(row["rank"]) <= 3 and bool(row["clicked"])
    }
    top_three_ctr = (
        len(clicked_top_three_sessions) / len(top_three_sessions) if top_three_sessions else 0.0
    )

    budget_violations = 0
    for item in items:
        run = run_by_id.get(UUID(str(item["run_id"])))
        gift_request = (
            request_by_id.get(UUID(str(run["gift_request_id"]))) if run else None
        )
        if gift_request is not None and int(item["price_centavos"]) > int(
            gift_request["budget_max_centavos"]
        ):
            budget_violations += 1

    first_order_by_request: dict[UUID, datetime] = {}
    for row in orders:
        if row.gift_request_id is None or row.gift_request_id not in request_by_id:
            continue
        created_at = _utc_datetime(row.created_at)
        current = first_order_by_request.get(row.gift_request_id)
        if current is None or created_at < current:
            first_order_by_request[row.gift_request_id] = created_at
    order_durations = []
    for request_id, order_created_at in first_order_by_request.items():
        raw_started = request_by_id[request_id].get("form_started_at") or request_by_id[
            request_id
        ].get("created_at")
        form_started = _utc_datetime(datetime.fromisoformat(str(raw_started)))
        seconds = (order_created_at - form_started).total_seconds()
        if seconds >= 0:
            order_durations.append(seconds)

    vendor_user_ids = set(
        (
            await session.execute(
                select(UserRoleORM.user_id).where(
                    UserRoleORM.role.in_(["vendor_owner", "vendor_staff"])
                )
            )
        ).scalars().all()
    )
    cancellation_events = (
        await session.execute(
            select(OrderEventORM).where(OrderEventORM.to_status == "cancelled")
        )
    ).scalars().all()
    vendor_cancelled_orders = {
        event.order_id for event in cancellation_events if event.actor_id in vendor_user_ids
    }
    vendor_cancellation_rate = len(vendor_cancelled_orders) / len(orders) if orders else 0.0

    shifts = (
        await mobility_client.list_shifts(active_only=False)
        if mobility_client is not None
        else []
    )
    assignments = (
        await mobility_client.list_assignments(active_only=False)
        if mobility_client is not None
        else []
    )
    assignment_by_order: dict[UUID, list[dict[str, object]]] = {}
    for assignment in assignments:
        oid = UUID(str(assignment["order_id"]))
        assignment_by_order.setdefault(oid, []).append(assignment)
    delivery_events = (
        await session.execute(
            select(OrderEventORM)
            .where(
                OrderEventORM.to_status.in_(
                    ["picked_up", "delivered", "failed_delivery", "refused_at_door"]
                )
            )
            .order_by(OrderEventORM.created_at.asc())
        )
    ).scalars().all()
    pickup_by_order: dict[UUID, datetime] = {}
    delivery_intervals_by_rider: dict[UUID, list[tuple[datetime, datetime]]] = {}
    now = datetime.now(UTC)
    for event in delivery_events:
        event_time = _utc_datetime(event.created_at)
        if event.to_status == "picked_up":
            pickup_by_order[event.order_id] = event_time
            continue
        pickup = pickup_by_order.pop(event.order_id, None)
        if pickup is None:
            continue
        matching = next(
            (
                assignment
                for assignment in assignment_by_order.get(event.order_id, [])
                if _utc_datetime(datetime.fromisoformat(str(assignment["assigned_at"])))
                <= event_time
                and (
                    assignment.get("completed_at") is None
                    or _utc_datetime(datetime.fromisoformat(str(assignment["completed_at"])))
                    >= pickup
                )
            ),
            None,
        )
        if matching is not None:
            delivery_intervals_by_rider.setdefault(
                UUID(str(matching["rider_id"])), []
            ).append((pickup, event_time))
    for order_id, pickup in pickup_by_order.items():
        active = next(
            (
                assignment
                for assignment in assignment_by_order.get(order_id, [])
                if assignment.get("status") == "active"
            ),
            None,
        )
        if active is not None:
            delivery_intervals_by_rider.setdefault(
                UUID(str(active["rider_id"])), []
            ).append((pickup, now))

    online_seconds = 0.0
    active_delivery_seconds = 0.0
    for shift in shifts:
        shift_start = _utc_datetime(datetime.fromisoformat(str(shift["started_at"])))
        raw_end = shift.get("ended_at")
        shift_end = (
            min(_utc_datetime(datetime.fromisoformat(str(raw_end))), now) if raw_end else now
        )
        if shift_end <= shift_start:
            continue
        online_seconds += (shift_end - shift_start).total_seconds()
        clipped = [
            (max(start, shift_start), min(end, shift_end))
            for start, end in delivery_intervals_by_rider.get(
                UUID(str(shift["rider_id"])), []
            )
            if min(end, shift_end) > max(start, shift_start)
        ]
        active_delivery_seconds += _union_seconds(clipped)

    return {
        "recommendation_sessions": recommendation_sessions,
        "recommendation_conversion_rate": round(conversion_rate, 4),
        "top_three_click_through_rate": round(top_three_ctr, 4),
        "median_time_to_order_seconds": round(median(order_durations), 1)
        if order_durations
        else None,
        "budget_violations": budget_violations,
        "rider_utilization": round(active_delivery_seconds / online_seconds, 4)
        if online_seconds
        else 0.0,
        "vendor_cancellation_rate": round(vendor_cancellation_rate, 4),
    }


async def get_admin_service(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> AdminService:
    mobility_client = get_mobility_client(request)
    return AdminService(
        audit_logs=SqlAlchemyAuditLogRepository(session),
        configs=SqlAlchemyConfigVersionRepository(session),
        flags=SqlAlchemyFeatureFlagRepository(session),
        vendors=SqlAlchemyVendorRepository(session),
        vendor_docs=SqlAlchemyVendorDocumentRepository(session),
        products=SqlAlchemyProductRepository(session),
        riders=HttpRiderRepository(mobility_client),
        orders=SqlAlchemyOrderRepository(session),
        remittances=SqlAlchemyCashRemittanceRepository(session),
        dispatch=HttpDispatchAdapter(mobility_client),
        clock=SystemClock(),
        ids=Uuid7Generator(),
    )


class ReassignRequest(BaseModel):
    rider_id: UUID


class ConfigPublishRequest(BaseModel):
    version_tag: str
    payload: dict[str, Any]


class FeatureFlagRequest(BaseModel):
    enabled: bool
    payload: dict[str, Any] = {}


class ZoneCreateRequest(BaseModel):
    name: str
    base_fee_centavos: int = Field(ge=0)
    polygon: list[tuple[float, float]] = Field(min_length=3)

    @field_validator("name")
    @classmethod
    def validate_name(cls, name: str) -> str:
        cleaned = name.strip()
        if not cleaned:
            raise ValueError("A service zone name is required")
        return cleaned

    @field_validator("polygon")
    @classmethod
    def validate_polygon(cls, polygon: list[tuple[float, float]]) -> list[tuple[float, float]]:
        if len(polygon) < 3:
            raise ValueError("A service zone polygon needs at least three points")
        if any(not -90 <= lat <= 90 or not -180 <= lng <= 180 for lat, lng in polygon):
            raise ValueError("Polygon coordinates must be valid latitude/longitude values")
        if len(set(polygon)) < 3:
            raise ValueError("A service zone polygon needs at least three unique points")
        return polygon


class ZoneUpdateRequest(ZoneCreateRequest):
    pass


class OrderNoteRequest(BaseModel):
    note: str


class AdminNotificationRequest(BaseModel):
    audience: Literal["All online riders", "Active vendors", "Buyer accounts"]
    message: str = Field(min_length=1, max_length=500)


class CustomerStatusRequest(BaseModel):
    is_active: bool


class VendorReviewRequest(BaseModel):
    reason: str = ""


class AdminOrderActionRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=255)


class RemittanceReconcileRequest(BaseModel):
    resolution_status: Literal["reconciled", "variance_resolved"] = "reconciled"
    reason: str = ""


class PayoutGenerateRequest(BaseModel):
    period_label: str = ""
    vendor_id: UUID | None = None


class PayoutMarkPaidRequest(BaseModel):
    transfer_reference: str


def _validate_runtime_config(payload: dict[str, Any]) -> None:
    numeric_bounds = {
        "offer_timeout_seconds": (5, 600),
        "cod_cap_centavos": (0, 100_000_000),
        "service_fee_centavos": (0, 10_000_000),
        "commission_pct": (0, 50),
        "rider_cash_cap_centavos": (0, 100_000_000),
        "m2_epsilon_pct": (0, 25),
        "cod_strike_block_after": (1, 10),
    }
    for key, (minimum, maximum) in numeric_bounds.items():
        value = payload.get(key)
        if value is None:
            continue
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not minimum <= value <= maximum
        ):
            raise ValidationError(f"{key} is outside its supported range")
        if key in {"offer_timeout_seconds", "cod_strike_block_after"} and int(value) != value:
            raise ValidationError(f"{key} must be a whole number")

    weights = payload.get("m1_weights")
    if weights is not None:
        weight_keys = {"w_occasion", "w_recipient", "w_tier", "w_local", "w_freshness"}
        if not isinstance(weights, dict) or not weight_keys.issubset(weights):
            raise ValidationError("All five M1 weights are required")
        values = [weights[key] for key in weight_keys]
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not 0 <= value <= 1
            for value in values
        ) or not math.isclose(sum(values), 1.0, abs_tol=0.01):
            raise ValidationError("M1 weights must be between 0 and 1 and sum to 1")

    fee_rules = payload.get("delivery_fee_rules")
    if fee_rules is not None:
        if not isinstance(fee_rules, dict):
            raise ValidationError("delivery_fee_rules must be an object")
        fee_bounds = {
            "base_fee_centavos": (0, 10_000_000),
            "distance_step_fee_centavos": (0, 10_000_000),
            "peak_surcharge_centavos": (0, 10_000_000),
            "distance_step_km": (0.1, 100),
            "peak_start_hour": (0, 23),
            "peak_end_hour": (0, 23),
        }
        for key, (minimum, maximum) in fee_bounds.items():
            value = fee_rules.get(key)
            if value is None:
                continue
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not minimum <= value <= maximum
            ):
                raise ValidationError(f"delivery_fee_rules.{key} is outside its supported range")
            if key in {"peak_start_hour", "peak_end_hour"} and int(value) != value:
                raise ValidationError(f"delivery_fee_rules.{key} must be a whole number")
        start = fee_rules.get("peak_start_hour", 17)
        end = fee_rules.get("peak_end_hour", 20)
        if start == end:
            raise ValidationError("Peak start and end hours must differ")


@router.post("/vendors/{vendor_id}/approve")
async def approve_vendor(
    vendor_id: UUID,
    payload: VendorReviewRequest | None = None,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    vendor = await service.approve_vendor(
        actor_id=principal.user_id,
        vendor_id=vendor_id,
        reason=payload.reason if payload else "",
    )
    return {"id": str(vendor.id), "approval_status": vendor.approval_status.value}


@router.post("/vendors/{vendor_id}/reject")
async def reject_vendor(
    vendor_id: UUID,
    payload: VendorReviewRequest | None = None,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    vendor = await service.reject_vendor(
        actor_id=principal.user_id,
        vendor_id=vendor_id,
        reason=payload.reason if payload else "",
    )
    return {"id": str(vendor.id), "approval_status": vendor.approval_status.value}


@router.post("/vendors/{vendor_id}/suspend")
async def suspend_vendor(
    vendor_id: UUID,
    payload: VendorReviewRequest | None = None,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    vendor = await service.suspend_vendor(
        actor_id=principal.user_id,
        vendor_id=vendor_id,
        reason=payload.reason if payload else "",
    )
    return {"id": str(vendor.id), "approval_status": vendor.approval_status.value}


@router.post("/riders/{rider_id}/verify")
async def verify_rider(
    rider_id: UUID,
    payload: VendorReviewRequest | None = None,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    rider = await service.verify_rider(
        actor_id=principal.user_id,
        rider_id=rider_id,
        reason=payload.reason if payload else "",
    )
    return {"id": str(rider.id), "verification_status": rider.verification_status.value}


@router.post("/riders/{rider_id}/suspend")
async def suspend_rider(
    rider_id: UUID,
    payload: VendorReviewRequest | None = None,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    rider = await service.suspend_rider(
        actor_id=principal.user_id,
        rider_id=rider_id,
        reason=payload.reason if payload else "",
    )
    return {"id": str(rider.id), "verification_status": rider.verification_status.value}


@router.post("/orders/{order_id}/reassign")
async def reassign_order(
    order_id: UUID,
    payload: ReassignRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    return await service.reassign_order_rider(
        actor_id=principal.user_id,
        order_id=order_id,
        new_rider_id=payload.rider_id,
    )


@router.post("/remittances/{remittance_id}/reconcile")
async def reconcile_remittance(
    remittance_id: UUID,
    payload: RemittanceReconcileRequest | None = None,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    rem = await service.reconcile_remittance(
        actor_id=principal.user_id,
        remittance_id=remittance_id,
        resolution_status=payload.resolution_status if payload else "reconciled",
        reason=payload.reason if payload else "",
    )
    return {"id": str(rem.id), "status": rem.status}


@router.post("/zones", status_code=201)
async def create_service_zone(
    payload: ZoneCreateRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    zone = await service._dispatch.create_zone(
        name=payload.name,
        base_fee_centavos=payload.base_fee_centavos,
        polygon=payload.polygon,
    )
    await service._log(
        actor_id=principal.user_id,
        action="zone.create",
        target_type="service_zone",
        target_id=str(zone.id),
        before=None,
        after={
            "name": zone.name,
            "base_fee_centavos": zone.base_fee.centavos,
            "polygon": [[lat, lng] for lat, lng in zone.polygon],
            "is_active": zone.is_active,
        },
    )
    return {"id": str(zone.id), "name": zone.name}


@router.put("/zones/{zone_id}")
async def update_service_zone(
    zone_id: UUID,
    payload: ZoneUpdateRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    from zippo_shared.clients import InternalServiceError

    existing_zones = await service._dispatch.list_zones()
    current = next((z for z in existing_zones if z.id == zone_id), None)
    before = (
        {
            "name": current.name,
            "base_fee_centavos": current.base_fee.centavos,
            "polygon": [[lat, lng] for lat, lng in current.polygon],
        }
        if current is not None
        else None
    )
    try:
        zone = await service._dispatch.update_zone(
            zone_id,
            name=payload.name.strip(),
            base_fee_centavos=payload.base_fee_centavos,
            polygon=payload.polygon,
        )
    except InternalServiceError as exc:
        if exc.status_code == 404:
            raise NotFoundError("Service zone not found") from exc
        raise
    await service._log(
        actor_id=principal.user_id,
        action="zone.update",
        target_type="service_zone",
        target_id=str(zone.id),
        before=before,
        after={
            "name": zone.name,
            "base_fee_centavos": zone.base_fee.centavos,
            "polygon": [[lat, lng] for lat, lng in zone.polygon],
        },
    )
    return {"id": str(zone.id), "name": zone.name}


@router.post("/orders/{order_id}/cancel")
async def admin_cancel_order(
    order_id: UUID,
    payload: AdminOrderActionRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    reason = payload.reason.strip()
    if not reason:
        raise ValidationError("A cancellation reason is required")
    order = await service._orders.get_by_id(order_id)
    if order is None:
        raise NotFoundError("Order not found")
    before_status = order.status.value
    event, _counts_as_strike = order.cancel(
        actor_id=principal.user_id,
        now=service._clock.now(),
        reason=f"Ops cancellation: {reason}",
    )
    await service._orders.save(order)
    await service._orders.append_event(event)
    product = await service._products.get_by_id(order.product_id)
    if product is not None:
        product.stock_qty += order.quantity
        await service._products.save(product)
    await service._log(
        actor_id=principal.user_id,
        action="order.cancel",
        target_type="order",
        target_id=str(order.id),
        before={"status": before_status},
        after={"status": order.status.value, "reason": reason},
    )
    return {"id": str(order.id), "status": order.status.value}


@router.post("/orders/{order_id}/strike", status_code=201)
async def admin_record_cod_strike(
    order_id: UUID,
    payload: AdminOrderActionRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
    service: AdminService = Depends(get_admin_service),
    request: Request = None,  # type: ignore[assignment]
) -> dict[str, str]:
    reason = payload.reason.strip()
    if not reason:
        raise ValidationError("A strike reason is required")
    order = await service._orders.get_by_id(order_id)
    if order is None:
        raise NotFoundError("Order not found")
    if order.payer_mode.value == "buyer_prepay":
        raise ForbiddenError("COD strikes can only be recorded for cash-on-delivery orders")
    before_count = int(
        (await session.execute(
            select(func.count(BuyerCodStrikeORM.id)).where(
                BuyerCodStrikeORM.buyer_id == order.buyer_id
            )
        )).scalar_one()
    )
    cash_service = await get_cash_service(request, session)
    strike = await cash_service.record_buyer_strike(
        buyer_id=order.buyer_id,
        order_id=order.id,
        reason=reason,
    )
    await service._log(
        actor_id=principal.user_id,
        action="buyer.cod_strike",
        target_type="order",
        target_id=str(order.id),
        before={"buyer_strike_count": before_count},
        after={"buyer_strike_count": before_count + 1, "reason": reason},
    )
    return {"id": str(strike.id), "order_id": str(order.id)}


@router.post("/config/versions", status_code=201)
async def publish_config_version(
    payload: ConfigPublishRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, object]:
    _validate_runtime_config(payload.payload)
    cfg = await service.publish_config_version(
        actor_id=principal.user_id,
        version_tag=payload.version_tag,
        payload=payload.payload,
    )
    return {"version_tag": cfg.version_tag, "payload": cfg.payload}


@router.put("/feature-flags/{key}")
async def update_feature_flag(
    key: str,
    payload: FeatureFlagRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, object]:
    flag = await service.set_feature_flag(
        actor_id=principal.user_id,
        key=key,
        enabled=payload.enabled,
        payload=payload.payload,
    )
    return {"key": flag.key, "enabled": flag.enabled}


@router.get("/overview")
async def get_admin_overview(
    request: Request,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, object]:
    mobility_client = get_mobility_client(request)
    metrics = {
        **await service.get_metrics_dashboard(),
        **await get_admin_performance_metrics(session, mobility_client),
    }
    orders = await service._orders.list_all()
    vendors = await service._vendors.list_all()
    riders = await service._riders.list_all()
    zones = await service._dispatch.list_zones()
    configs = await service._configs.list_versions()
    audits = await service._audit.list_recent(limit=25)

    users = {
        u.id: u for u in (await session.execute(select(UserORM))).scalars().all()
    }
    products = {
        p.id: p for p in (await session.execute(select(ProductORM))).scalars().all()
    }
    vendors_by_id = {v.id: v for v in vendors}

    active_shifts = {
        UUID(str(s["rider_id"]))
        for s in await mobility_client.list_shifts(active_only=True)
    }
    active_assignments = await mobility_client.list_assignments(active_only=True)
    rider_active_count: dict[UUID, int] = {}
    order_assigned_rider: dict[UUID, UUID] = {}
    for a in active_assignments:
        rid = UUID(str(a["rider_id"]))
        oid = UUID(str(a["order_id"]))
        rider_active_count[rid] = rider_active_count.get(rid, 0) + 1
        order_assigned_rider[oid] = rid

    rider_balances = {
        b.rider_id: b.balance_centavos
        for b in (await session.execute(select(RiderCashBalanceORM))).scalars().all()
    }
    rider_locs: dict[UUID, tuple[float, float]] = {}
    for r in riders:
        loc_row = await mobility_client.get_latest_rider_location(r.id)
        if loc_row is not None:
            rider_locs[r.id] = (float(loc_row["lat"]), float(loc_row["lng"]))

    vendor_product_counts: dict[UUID, int] = {}
    vendor_categories: dict[UUID, str] = {}
    for p in products.values():
        vendor_product_counts[p.vendor_id] = vendor_product_counts.get(p.vendor_id, 0) + 1
        vendor_categories.setdefault(p.vendor_id, p.category_name)

    vendor_docs = (await session.execute(select(VendorDocumentORM))).scalars().all()
    vendor_docs_map: dict[UUID, list[dict[str, str]]] = {}
    for d in vendor_docs:
        vendor_docs_map.setdefault(d.vendor_id, []).append(
            {"id": str(d.id), "doc_type": d.doc_type, "file_url": d.file_url, "status": d.status}
        )

    rider_docs = await mobility_client.list_rider_docs()
    rider_docs_map: dict[UUID, list[dict[str, str]]] = {}
    for d in rider_docs:
        rider_docs_map.setdefault(UUID(str(d["rider_id"])), []).append(
            {
                "id": str(d["id"]),
                "doc_type": str(d["doc_type"]),
                "file_url": str(d["file_url"]),
                "status": str(d["status"]),
            }
        )

    active_statuses = {
        OrderStatus.AWAITING_VENDOR,
        OrderStatus.ACCEPTED,
        OrderStatus.PREPARING,
        OrderStatus.READY,
        OrderStatus.RIDER_ASSIGNED,
        OrderStatus.PICKED_UP,
        OrderStatus.NEEDS_DISPATCH,
    }
    active_deliveries = sum(1 for o in orders if o.status in active_statuses)
    total_cash_held = sum(rider_balances.values())
    late_risk_cutoff = datetime.now(UTC).timestamp() + getattr(
        request.app.state.settings, "late_risk_slack_threshold_seconds", 900
    )

    enriched_metrics = {
        **metrics,
        "active_deliveries": active_deliveries,
        "cash_held_centavos": total_cash_held,
        "online_riders_count": len(active_shifts),
    }

    return {
        "metrics": enriched_metrics,
        "orders": [
            {
                "id": str(o.id),
                "order_code": o.order_code,
                "status": o.status.value,
                "payer_mode": o.payer_mode.value,
                "total_centavos": o.total.centavos,
                "recipient_name": o.recipient_name,
                "recipient_address": o.recipient_address,
                "recipient_lat": o.recipient_point.lat,
                "recipient_lng": o.recipient_point.lng,
                "buyer_name": users[o.buyer_id].full_name if o.buyer_id in users else "",
                "vendor_name": vendors_by_id[o.vendor_id].shop_name
                if o.vendor_id in vendors_by_id
                else "",
                "vendor_lat": vendors_by_id[o.vendor_id].point.lat
                if o.vendor_id in vendors_by_id
                else None,
                "vendor_lng": vendors_by_id[o.vendor_id].point.lng
                if o.vendor_id in vendors_by_id
                else None,
                "product_name": products[o.product_id].name if o.product_id in products else "",
                "assigned_rider_id": str(order_assigned_rider[o.id])
                if o.id in order_assigned_rider
                else None,
                "window_start": o.window.start.isoformat(),
                "window_end": o.window.end.isoformat(),
                "late_risk": o.status in active_statuses
                and o.window.end.timestamp() <= late_risk_cutoff,
                "events": [
                    {
                        "from_status": ev.from_status.value if ev.from_status else None,
                        "to_status": ev.to_status.value,
                        "reason": ev.reason,
                        "created_at": ev.created_at.isoformat(),
                    }
                    for ev in o.events
                ],
            }
            for o in orders[:50]
        ],
        "vendors": [
            {
                "id": str(v.id),
                "shop_name": v.shop_name,
                "category": vendor_categories.get(v.id, "General"),
                "area": v.area,
                "address_line": v.address_line,
                "lat": v.point.lat,
                "lng": v.point.lng,
                "product_count": vendor_product_counts.get(v.id, 0),
                "approval_status": v.approval_status.value,
                "documents": vendor_docs_map.get(v.id, []),
            }
            for v in vendors
        ],
        "riders": [
            {
                "id": str(r.id),
                "full_name": r.full_name,
                "vehicle_type": r.vehicle_type,
                "verification_status": r.verification_status.value,
                "online": r.id in active_shifts,
                "active_jobs": rider_active_count.get(r.id, 0),
                "cash_held_centavos": rider_balances.get(r.id, 0),
                "lat": rider_locs[r.id][0] if r.id in rider_locs else 14.835,
                "lng": rider_locs[r.id][1] if r.id in rider_locs else 120.283,
                "documents": rider_docs_map.get(r.id, []),
            }
            for r in riders
        ],
        "zones": [
            {
                "id": str(z.id),
                "name": z.name,
                "base_fee_centavos": z.base_fee.centavos,
                "polygon": z.polygon,
                "is_active": z.is_active,
            }
            for z in zones
        ],
        "config_versions": [
            {
                "version_tag": c.version_tag,
                "payload": c.payload,
                "actor_name": users[c.created_by].full_name
                if c.created_by and c.created_by in users
                else "System",
                "created_at": c.created_at.isoformat(),
            }
            for c in configs
        ],
        "audit_logs": [
            {
                "id": str(e.id),
                "actor_name": users[e.actor_id].full_name
                if e.actor_id and e.actor_id in users
                else "System",
                "action": e.action,
                "target_type": e.target_type,
                "target_id": e.target_id,
                "before_state": e.before_state,
                "after_state": e.after_state,
                "created_at": e.created_at.isoformat(),
            }
            for e in audits
        ],
    }


@router.get("/customers")
async def list_customers(
    request: Request,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
) -> list[dict[str, object]]:
    _, active_config = await load_active_config_payload(session)
    base_cap_c = int(
        active_config.get(
            "cod_cap_centavos", request.app.state.settings.default_new_buyer_cod_cap_centavos
        )
    )
    block_after_strikes = max(1, int(active_config.get("cod_strike_block_after", 3)))
    all_users = (await session.execute(select(UserORM))).scalars().all()
    buyers = [u for u in all_users if any(r.role == UserRole.BUYER.value for r in u.roles)]
    order_counts = {
        uid: cnt
        for uid, cnt in (
            await session.execute(
                select(OrderORM.buyer_id, func.count(OrderORM.id)).group_by(OrderORM.buyer_id)
            )
        ).all()
    }
    strike_counts = {
        uid: cnt
        for uid, cnt in (
            await session.execute(
                select(BuyerCodStrikeORM.buyer_id, func.count(BuyerCodStrikeORM.id)).group_by(
                    BuyerCodStrikeORM.buyer_id
                )
            )
        ).all()
    }
    out: list[dict[str, object]] = []
    for b in buyers:
        strikes = int(strike_counts.get(b.id, 0))
        try:
            assert_buyer_cod_limit(
                base_cap=Money(centavos=base_cap_c),
                strike_count=strikes,
                order_total=Money(centavos=0),
                block_after_strikes=block_after_strikes,
            )
            cod_blocked = False
        except Exception:
            cod_blocked = True
        if strikes >= block_after_strikes or cod_blocked:
            limit_c = 0
        elif strikes == 2:
            limit_c = base_cap_c // 2
        elif strikes == 1:
            limit_c = (base_cap_c * 2) // 3
        else:
            limit_c = base_cap_c
        out.append(
            {
                "id": str(b.id),
                "full_name": b.full_name,
                "email": b.email,
                "phone": b.phone,
                "phone_verified": b.phone_verified,
                "is_active": b.is_active,
                "order_count": int(order_counts.get(b.id, 0)),
                "strike_count": strikes,
                "cod_limit_centavos": limit_c,
            }
        )
    return out


@router.patch("/customers/{user_id}/status")
async def update_customer_status(
    user_id: UUID,
    payload: CustomerStatusRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, object]:
    user = await session.get(UserORM, user_id)
    if user is None:
        raise NotFoundError("Customer not found")
    before_active = user.is_active
    user.is_active = payload.is_active
    await session.flush()
    await service._log(
        actor_id=principal.user_id,
        action="customer.status.update",
        target_type="customer",
        target_id=str(user.id),
        before={"is_active": before_active},
        after={"is_active": user.is_active},
    )
    return {"id": str(user.id), "is_active": user.is_active}


@router.get("/cash")
async def get_admin_cash_board(
    request: Request,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, object]:
    collections = (await session.execute(select(CodCollectionORM))).scalars().all()
    balances = (await session.execute(select(RiderCashBalanceORM))).scalars().all()
    remittances = await SqlAlchemyCashRemittanceRepository(session).list_all()
    entries = await SqlAlchemyLedgerRepository(session).list_recent(limit=50)
    riders = {
        r.id: r.full_name for r in await HttpRiderRepository(get_mobility_client(request)).list_all()
    }
    orders = {
        o.id: o.order_code for o in (await session.execute(select(OrderORM))).scalars().all()
    }
    collected_c = sum(c.amount_centavos for c in collections)
    held_c = sum(b.balance_centavos for b in balances)
    remitted_c = sum(r.remitted.centavos for r in remittances)
    variance_c = sum(
        r.variance.centavos for r in remittances if r.status in {"variance_pending", "pending"}
    )
    return {
        "collected_today_centavos": collected_c,
        "held_by_riders_centavos": held_c,
        "active_balances_count": sum(1 for b in balances if b.balance_centavos > 0),
        "remitted_centavos": remitted_c,
        "reconciled_batches_count": sum(
            1 for r in remittances if r.status in {"reconciled", "variance_resolved"}
        ),
        "variance_centavos": variance_c,
        "ledger_entries": [
            {
                "id": str(e.id),
                "account_code": e.account_code,
                "order_code": orders.get(e.order_id, "Remittance") if e.order_id else "Remittance",
                "debit_centavos": e.debit.centavos,
                "credit_centavos": e.credit.centavos,
                "memo": e.memo,
                "created_at": e.created_at.isoformat(),
            }
            for e in entries
        ],
        "remittances": [
            {
                "id": str(r.id),
                "rider_name": riders.get(r.rider_id, str(r.rider_id)[:8]),
                "expected_centavos": r.expected.centavos,
                "remitted_centavos": r.remitted.centavos,
                "variance_centavos": r.variance.centavos,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in remittances
        ],
    }


@router.get("/payouts")
async def list_admin_vendor_payouts(
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, object]:
    vendors = {v.id: v for v in await SqlAlchemyVendorRepository(session).list_all()}
    payouts = await SqlAlchemyVendorPayoutRepository(session).list_all()
    all_orders = await SqlAlchemyOrderRepository(session).list_all()
    eligible_by_vendor: dict[UUID, int] = {}
    for o in all_orders:
        if o.status == OrderStatus.CASH_REMITTED and o.payout_id is None:
            eligible_by_vendor[o.vendor_id] = eligible_by_vendor.get(o.vendor_id, 0) + 1
    return {
        "eligible_vendors_count": len(eligible_by_vendor),
        "eligible_orders_count": sum(eligible_by_vendor.values()),
        "payouts": [
            {
                "id": str(p.id),
                "vendor_id": str(p.vendor_id),
                "shop_name": vendors[p.vendor_id].shop_name
                if p.vendor_id in vendors
                else str(p.vendor_id)[:8],
                "payout_method": vendors[p.vendor_id].payout_method
                if p.vendor_id in vendors
                else "",
                "payout_account_name": vendors[p.vendor_id].payout_account_name
                if p.vendor_id in vendors
                else "",
                "payout_account_number": vendors[p.vendor_id].payout_account_number
                if p.vendor_id in vendors
                else "",
                "payout_cadence": vendors[p.vendor_id].payout_cadence
                if p.vendor_id in vendors
                else "weekly",
                "period_label": p.period_label,
                "gross_centavos": p.gross.centavos,
                "commission_centavos": p.commission.centavos,
                "net_centavos": p.net.centavos,
                "status": p.status,
                "transfer_reference": p.transfer_reference,
                "paid_at": p.paid_at.isoformat() if p.paid_at else None,
                "created_at": p.created_at.isoformat(),
            }
            for p in payouts
        ],
    }


@router.post("/payouts/generate", status_code=201)
async def generate_admin_vendor_payouts(
    payload: PayoutGenerateRequest | None = None,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
    service: AdminService = Depends(get_admin_service),
    request: Request = None,  # type: ignore[assignment]
) -> dict[str, object]:
    cash_svc = await get_cash_service(request, session)
    period = (
        payload.period_label.strip()
        if payload and payload.period_label.strip()
        else f"COD Settlement {datetime.now(UTC).strftime('%Y-%m-%d')}"
    )
    if payload and payload.vendor_id:
        target_ids = [payload.vendor_id]
    else:
        all_orders = await service._orders.list_all()
        target_ids = sorted(
            {
                o.vendor_id
                for o in all_orders
                if o.status == OrderStatus.CASH_REMITTED and o.payout_id is None
            },
            key=str,
        )
    generated = []
    for vid in target_ids:
        payout = await cash_svc.generate_vendor_payout(vendor_id=vid, period_label=period)
        generated.append(str(payout.id))
        await service._log(
            actor_id=principal.user_id,
            action="payout.generate",
            target_type="vendor_payout",
            target_id=str(payout.id),
            before=None,
            after={"vendor_id": str(vid), "net_centavos": payout.net.centavos},
        )
    return {"generated_count": len(generated), "payout_ids": generated}


@router.post("/payouts/{payout_id}/mark-paid")
async def mark_admin_vendor_payout_paid(
    payout_id: UUID,
    payload: PayoutMarkPaidRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
    service: AdminService = Depends(get_admin_service),
    request: Request = None,  # type: ignore[assignment]
) -> dict[str, object]:
    cash_svc = await get_cash_service(request, session)
    payout = await cash_svc.mark_vendor_payout_paid(
        payout_id=payout_id,
        actor_id=principal.user_id,
        transfer_reference=payload.transfer_reference,
    )
    await service._log(
        actor_id=principal.user_id,
        action="payout.mark_paid",
        target_type="vendor_payout",
        target_id=str(payout.id),
        before={"status": "scheduled"},
        after={"status": payout.status, "transfer_reference": payout.transfer_reference},
    )
    return {
        "id": str(payout.id),
        "status": payout.status,
        "transfer_reference": payout.transfer_reference,
        "paid_at": payout.paid_at.isoformat() if payout.paid_at else None,
    }


@router.get("/intelligence")
async def get_admin_intelligence(
    request: Request,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, object]:
    runs = await get_mobility_client(request).list_recent_recommendation_runs(limit=25)
    flags = await service._flags.list_all()
    zones = await service._dispatch.list_zones()
    online_riders = await service._dispatch.list_online_verified_riders()
    latest_cfg = await service._configs.get_latest()
    return {
        "config_version": latest_cfg.version_tag if latest_cfg else "v1.4",
        "runs_count": len(runs),
        "latest_run": runs[0] if runs else None,
        "runs": runs,
        "active_zones_count": len(zones),
        "online_riders_count": len(online_riders),
        "feature_flags": [
            {"key": f.key, "enabled": f.enabled, "payload": f.payload} for f in flags
        ],
    }


@router.get("/notifications")
async def list_admin_notifications(
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
) -> list[dict[str, object]]:
    rows = (
        (
            await session.execute(
                select(NotificationORM).order_by(NotificationORM.created_at.desc()).limit(30)
            )
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": str(n.id),
            "channel": n.channel,
            "template": n.template,
            "status": n.status,
            "payload": n.payload,
            "created_at": n.created_at.isoformat(),
        }
        for n in rows
    ]


@router.post("/notifications", status_code=201)
async def send_admin_notification(
    payload: AdminNotificationRequest,
    request: Request,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, object]:
    if payload.audience == "All online riders":
        mobility_client = get_mobility_client(request)
        active_shift_rider_ids = {
            str(s["rider_id"]) for s in await mobility_client.list_shifts(active_only=True)
        }
        all_riders = await mobility_client.list_riders()
        target_ids = {
            UUID(str(r["user_id"]))
            for r in all_riders
            if str(r["id"]) in active_shift_rider_ids
            and str(r.get("verification_status")) == "verified"
        }
    elif payload.audience == "Active vendors":
        active_vendor_ids = select(VendorORM.id).where(
            VendorORM.approval_status == "approved",
            VendorORM.is_open.is_(True),
        )
        owner_ids = (
            await session.execute(
                select(VendorORM.owner_user_id).where(VendorORM.id.in_(active_vendor_ids))
            )
        ).scalars().all()
        member_ids = (
            await session.execute(
                select(VendorMemberORM.user_id).where(VendorMemberORM.vendor_id.in_(active_vendor_ids))
            )
        ).scalars().all()
        target_ids = set(owner_ids) | set(member_ids)
    else:
        target_ids = set(
            (
                await session.execute(
                    select(UserRoleORM.user_id).where(UserRoleORM.role == UserRole.BUYER.value)
                )
            ).scalars().all()
        )
    targets = (
        (
            await session.execute(
                select(UserORM).where(UserORM.id.in_(target_ids), UserORM.is_active.is_(True))
            )
        )
        .scalars()
        .all()
        if target_ids
        else []
    )
    sender = getattr(request.app.state, "notification_sender", None) or StubNotificationSender()
    notification_service = NotificationService(
        repo=SqlAlchemyNotificationRepository(session),
        sender=sender,
        jobs=PostgresJobQueueAdapter(session),
        clock=SystemClock(),
        ids=Uuid7Generator(),
    )
    template = f"ops.broadcast.{payload.audience.lower().replace(' ', '_')}"
    status_counts: dict[str, int] = {}
    for target in targets:
        record = await notification_service.send_transactional(
            user_id=target.id,
            channel=NotificationChannel.PUSH,
            template=template,
            payload={"audience": payload.audience, "message": payload.message.strip()},
        )
        status_counts[record.status.value] = status_counts.get(record.status.value, 0) + 1
        if record.status == NotificationStatus.RETRYING:
            await notification_service.enqueue_notification_job(
                user_id=target.id,
                channel=NotificationChannel.PUSH,
                template=template,
                payload={"audience": payload.audience, "message": payload.message.strip()},
                dedupe_key=f"admin-broadcast:{record.id}",
            )
    await service._log(
        actor_id=principal.user_id,
        action="notification.broadcast",
        target_type="notification_audience",
        target_id=payload.audience,
        before=None,
        after={
            "attempted_count": len(targets),
            "status_counts": status_counts,
            "message": payload.message.strip(),
        },
    )
    return {
        "recipient_count": len(targets),
        "audience": payload.audience,
        "status_counts": status_counts,
    }


@router.post("/orders/{order_id}/note", status_code=201)
async def add_order_support_note(
    order_id: UUID,
    payload: OrderNoteRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    order = await service._orders.get_by_id(order_id)
    if order is None:
        raise NotFoundError("Order not found")
    now = datetime.now(UTC)
    session.add(
        OrderEventORM(
            id=uuid7(),
            order_id=order_id,
            from_status=order.status.value,
            to_status=order.status.value,
            actor_id=principal.user_id,
            reason=f"Ops note: {payload.note.strip()}",
            created_at=now,
        )
    )
    await session.flush()
    await service._log(
        actor_id=principal.user_id,
        action="order.note.add",
        target_type="order",
        target_id=str(order_id),
        before={"status": order.status.value},
        after={"status": order.status.value, "note": payload.note.strip()},
    )
    return {"order_id": str(order_id), "note": payload.note.strip()}


@router.get("/metrics")
async def get_metrics_dashboard(
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, object]:
    return {
        **await service.get_metrics_dashboard(),
        **await get_admin_performance_metrics(session),
    }


@router.get("/audit-logs")
async def list_audit_logs(
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    session: AsyncSession = Depends(get_db_session),
    service: AdminService = Depends(get_admin_service),
) -> list[dict[str, object]]:
    entries = await service._audit.list_recent()
    users = {
        u.id: u.full_name for u in (await session.execute(select(UserORM))).scalars().all()
    }
    return [
        {
            "id": str(e.id),
            "actor_id": str(e.actor_id) if e.actor_id else None,
            "actor_name": users.get(e.actor_id, "System") if e.actor_id else "System",
            "action": e.action,
            "target_type": e.target_type,
            "target_id": e.target_id,
            "before_state": e.before_state,
            "after_state": e.after_state,
            "created_at": e.created_at.isoformat(),
        }
        for e in entries
    ]

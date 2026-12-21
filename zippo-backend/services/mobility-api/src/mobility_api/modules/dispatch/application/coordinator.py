"""Automated dispatch coordination over internal HTTP (mobility-api -> core-api)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from mobility_api.modules.dispatch.application.use_cases import DispatchService
from mobility_api.modules.dispatch.domain.models import AssignmentStatus, DispatchOffer, OfferStatus
from mobility_api.modules.dispatch.infrastructure.models import (
    DeliveryAssignmentORM,
    DispatchOfferORM,
)
from zippo_shared.clients import CoreHttpClient
from zippo_shared.domain.enums import NotificationChannel, OrderStatus
from zippo_shared.domain.value_objects import GeoPoint
from zippo_shared.infrastructure.messaging import NotificationEnqueueClient


def _utc(dt: datetime | str) -> datetime:
    parsed = dt if isinstance(dt, datetime) else datetime.fromisoformat(dt)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


async def over_cap_rider_ids(core_client: CoreHttpClient | None) -> set[UUID]:
    """Fetch rider IDs whose held COD cash has reached or exceeded carry cap via core-api."""
    if core_client is None:
        return set()
    try:
        return {UUID(rid) for rid in await core_client.get_over_cap_riders()}
    except Exception:
        return set()


async def auto_dispatch_ready_order(
    session: AsyncSession,
    dispatch_service: DispatchService,
    order_id: UUID,
    *,
    core_client: CoreHttpClient | None = None,
) -> DispatchOffer | None:
    """Rank online feasible riders via M3 and send an offer, or escalate to ops via core-api."""
    if core_client is None:
        return None
    order = await core_client.get_order_summary(order_id)
    if order is None:
        return None
    if order.get("status") not in {OrderStatus.READY.value, OrderStatus.NEEDS_DISPATCH.value}:
        return None

    vendor_pt = GeoPoint(
        lat=float(order.get("vendor_lat", 14.835)),
        lng=float(order.get("vendor_lng", 120.283)),
    )
    prepay_pt = (
        GeoPoint(lat=float(order["prepay_lat"]), lng=float(order["prepay_lng"]))
        if order.get("payer_mode") == "buyer_prepay"
        and order.get("prepay_lat") is not None
        and order.get("prepay_lng") is not None
        else None
    )
    excluded = await over_cap_rider_ids(core_client)
    offer = await dispatch_service.auto_dispatch_order(
        order_id=order_id,
        vendor_point=vendor_pt,
        dropoff_point=GeoPoint(
            lat=float(order["recipient_lat"]), lng=float(order["recipient_lng"])
        ),
        window_start=_utc(str(order["window_start"])),
        window_end=_utc(str(order["window_end"])),
        prepay_cash_point=prepay_pt,
        excluded_rider_ids=excluded,
    )
    if offer is None and order.get("status") == OrderStatus.READY.value:
        await core_client.transition_order_from_dispatch(
            order_id,
            target_status=OrderStatus.NEEDS_DISPATCH.value,
            actor_id=None,
            reason="No feasible online rider available; escalated to ops",
        )
    return offer


async def candidate_fallback_riders_for_order(
    session: AsyncSession,
    dispatch_service: DispatchService,
    order_id: UUID,
    *,
    core_client: CoreHttpClient | None = None,
) -> list[UUID]:
    """Return remaining ranked feasible rider IDs for an order (excluding over-cap/prior)."""
    if core_client is None:
        return []
    order = await core_client.get_order_summary(order_id)
    if order is None:
        return []
    vendor_pt = GeoPoint(
        lat=float(order.get("vendor_lat", 14.835)),
        lng=float(order.get("vendor_lng", 120.283)),
    )
    prepay_pt = (
        GeoPoint(lat=float(order["prepay_lat"]), lng=float(order["prepay_lng"]))
        if order.get("payer_mode") == "buyer_prepay"
        and order.get("prepay_lat") is not None
        and order.get("prepay_lng") is not None
        else None
    )
    excluded = await over_cap_rider_ids(core_client)
    return await dispatch_service.rank_candidate_riders_for_order(
        order_id=order_id,
        vendor_point=vendor_pt,
        dropoff_point=GeoPoint(
            lat=float(order["recipient_lat"]), lng=float(order["recipient_lng"])
        ),
        window_start=_utc(str(order["window_start"])),
        window_end=_utc(str(order["window_end"])),
        prepay_cash_point=prepay_pt,
        excluded_rider_ids=excluded,
    )


async def run_dispatch_and_late_risk_sweep(
    session: AsyncSession,
    dispatch_service: DispatchService,
    *,
    core_client: CoreHttpClient | None = None,
    notifier: NotificationEnqueueClient | None = None,
) -> dict[str, int]:
    """Expire timed-out dispatch offers and run late-risk checks against core-api."""
    now = datetime.now(UTC)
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
        sent = await auto_dispatch_ready_order(
            session, dispatch_service, oid, core_client=core_client
        )
        if sent is not None:
            cascaded_count += 1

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
    if notifier is not None and active_assignments and core_client is not None:
        try:
            ops_user_id = await core_client.get_ops_recipient()
        except Exception:
            ops_user_id = None

    if core_client is not None:
        for assignment in active_assignments:
            order = await core_client.get_order_summary(assignment.order_id)
            if order is None or order.get("status") not in {
                OrderStatus.RIDER_ASSIGNED.value,
                OrderStatus.PICKED_UP.value,
            }:
                continue
            alert = await dispatch_service.evaluate_late_risk(
                order_id=assignment.order_id,
                rider_id=assignment.rider_id,
                dropoff_point=GeoPoint(
                    lat=float(order["recipient_lat"]),
                    lng=float(order["recipient_lng"]),
                ),
                window_end=_utc(str(order["window_end"])),
            )
            if alert is not None:
                late_warnings += 1
                if notifier is not None and ops_user_id is not None:
                    await notifier.enqueue_notification_job(
                        user_id=ops_user_id,
                        channel=NotificationChannel.PUSH,
                        template="dispatch.late_warning",
                        payload={
                            "order_id": str(assignment.order_id),
                            "order_code": str(order.get("order_code", "")),
                            "rider_id": str(assignment.rider_id),
                            "slack_seconds": alert.slack_seconds,
                        },
                        dedupe_key=f"late_warning:{assignment.order_id}",
                    )

    return {
        "expired_offers": expired_count,
        "cascaded_offers": cascaded_count,
        "late_warnings": late_warnings,
    }

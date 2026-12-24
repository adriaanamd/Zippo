"""VRPTW order-to-stop builders and datetime parsing helpers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from zippo_shared.domain.value_objects import GeoPoint

from mobility_api.modules.intelligence.domain.m3.models import DeliveryQuoteRequest, RouteStop
from mobility_api.modules.intelligence.domain.m3.routing.constants import (
    DEFAULT_PICKUP_SERVICE_MINUTES,
    DEFAULT_PREPAY_SERVICE_SECONDS,
    DEFAULT_SERVICE_MINUTES,
    OPEN_HORIZON_HOURS,
)
from mobility_api.modules.intelligence.domain.m3.routing.geo import (
    Order,
    Point,
    haversine_km,
    safe_float,
    safe_int,
)
from mobility_api.modules.intelligence.domain.m3.scoring.heuristics import (
    order_points,
    urgency_penalty_values,
)


@dataclass(frozen=True, slots=True)
class BatchOrderItem:
    """Normalized order representation used by the VRPTW batch solver."""

    order_id: UUID | str
    stops: tuple[RouteStop, ...]
    pickup: Point
    dropoff: Point
    priority: int
    promised_minutes: int
    earliest_ready: datetime
    latest_dropoff: datetime
    direct_km: float
    urgency_sec: float


def build_order_stops(
    *,
    order_id: UUID | str,
    vendor_point: GeoPoint,
    dropoff_point: GeoPoint,
    prep_ready_at: datetime,
    window_start: datetime,
    window_end: datetime,
    now: datetime,
    parcel_units: int,
    priority: int,
    prepay_cash_point: GeoPoint | None,
    pickup_window_end: datetime | None,
    pickup_service_seconds: int,
    dropoff_service_seconds: int,
) -> tuple[RouteStop, ...]:
    """Build precedence-ordered stops: [cash_collect ->] pickup -> dropoff."""
    pickup_latest = pickup_window_end or window_end
    stops: list[RouteStop] = []
    if prepay_cash_point is not None:
        stops.append(
            RouteStop(
                order_id=order_id,
                action="cash_collect",
                point=prepay_cash_point,
                earliest=now,
                latest=pickup_latest,
                service_seconds=DEFAULT_PREPAY_SERVICE_SECONDS,
                load_delta=0,
                priority=priority,
            )
        )
    stops.append(
        RouteStop(
            order_id=order_id,
            action="pickup",
            point=vendor_point,
            earliest=prep_ready_at,
            latest=pickup_latest,
            service_seconds=pickup_service_seconds,
            load_delta=parcel_units,
            priority=priority,
        )
    )
    stops.append(
        RouteStop(
            order_id=order_id,
            action="dropoff",
            point=dropoff_point,
            earliest=window_start,
            latest=window_end,
            service_seconds=dropoff_service_seconds,
            load_delta=-parcel_units,
            priority=priority,
        )
    )
    return tuple(stops)


def stops_from_quote_request(request: DeliveryQuoteRequest) -> tuple[RouteStop, ...]:
    return build_order_stops(
        order_id=request.order_id,
        vendor_point=request.vendor_point,
        dropoff_point=request.dropoff_point,
        prep_ready_at=request.now + timedelta(minutes=max(request.prep_minutes, 0)),
        window_start=request.window_start,
        window_end=request.window_end,
        now=request.now,
        parcel_units=max(request.parcel_units, 1),
        priority=request.priority,
        prepay_cash_point=request.prepay_cash_point,
        pickup_window_end=request.pickup_window_end,
        pickup_service_seconds=int(round(max(request.pickup_service_minutes, 0.0) * 60)),
        dropoff_service_seconds=int(round(max(request.service_minutes, 0.0) * 60)),
    )


def parse_datetime(raw: Any, reference_time: datetime) -> datetime | None:
    if isinstance(raw, datetime):
        return raw if raw.tzinfo is not None else raw.replace(tzinfo=reference_time.tzinfo or UTC)
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = datetime.fromisoformat(raw.strip())
            return (
                parsed
                if parsed.tzinfo is not None
                else parsed.replace(tzinfo=reference_time.tzinfo or UTC)
            )
        except ValueError:
            return None
    return None


def batch_item_from_order_dict(order: Order, reference_time: datetime) -> BatchOrderItem:
    pickup_pt, dropoff_pt = order_points(order)
    vendor_geo = GeoPoint(pickup_pt[0], pickup_pt[1])
    dropoff_geo = GeoPoint(dropoff_pt[0], dropoff_pt[1])

    prep_minutes = max(safe_int(order.get("prep_minutes"), 0), 0)
    ready_at = parse_datetime(order.get("ready_at"), reference_time) or (
        reference_time + timedelta(minutes=prep_minutes)
    )

    promised = safe_int(order.get("promised_minutes"), 0)
    win_start = parse_datetime(order.get("window_start"), reference_time)
    if win_start is None:
        win_start_min = order.get("window_start_minutes")
        win_start = (
            reference_time + timedelta(minutes=safe_float(win_start_min, 0.0))
            if win_start_min not in (None, "")
            else reference_time
        )

    win_end = parse_datetime(order.get("window_end"), reference_time)
    if win_end is None:
        win_end_min = order.get("window_end_minutes")
        if win_end_min not in (None, ""):
            win_end = reference_time + timedelta(minutes=safe_float(win_end_min, 0.0))
        elif promised > 0:
            win_end = reference_time + timedelta(minutes=promised)
        else:
            win_end = reference_time + timedelta(hours=OPEN_HORIZON_HOURS)

    prepay_point: GeoPoint | None = None
    if order.get("prepay_lat") not in (None, "") and order.get("prepay_lng") not in (None, ""):
        prepay_point = GeoPoint(
            safe_float(order.get("prepay_lat")),
            safe_float(order.get("prepay_lng")),
        )

    order_id = order.get("id")
    priority = safe_int(order.get("priority"), 0)
    parcel_units = max(safe_int(order.get("parcel_units"), 1), 1)
    pickup_win_end = parse_datetime(order.get("pickup_window_end"), reference_time)
    service_minutes = safe_float(order.get("service_minutes"), DEFAULT_SERVICE_MINUTES)

    stops = build_order_stops(
        order_id=order_id,
        vendor_point=vendor_geo,
        dropoff_point=dropoff_geo,
        prep_ready_at=ready_at,
        window_start=win_start,
        window_end=win_end,
        now=reference_time,
        parcel_units=parcel_units,
        priority=priority,
        prepay_cash_point=prepay_point,
        pickup_window_end=pickup_win_end,
        pickup_service_seconds=int(round(DEFAULT_PICKUP_SERVICE_MINUTES * 60)),
        dropoff_service_seconds=int(round(max(service_minutes, 0.0) * 60)),
    )
    return BatchOrderItem(
        order_id=order_id,
        stops=stops,
        pickup=pickup_pt,
        dropoff=dropoff_pt,
        priority=priority,
        promised_minutes=promised,
        earliest_ready=ready_at,
        latest_dropoff=win_end,
        direct_km=haversine_km(pickup_pt, dropoff_pt),
        urgency_sec=urgency_penalty_values(priority, promised) * 60.0,
    )

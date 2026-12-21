"""Pure cross-service delivery fee calculation shared by Core and Mobility."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Protocol
from zoneinfo import ZoneInfo

from zippo_shared.domain.value_objects import GeoPoint, Money


class _ZoneLike(Protocol):
    @property
    def base_fee(self) -> Money: ...

    def contains(self, point: GeoPoint) -> bool: ...


def distance_km(start: GeoPoint, end: GeoPoint) -> float:
    earth_radius_km = 6371.0088
    lat1, lat2 = math.radians(start.lat), math.radians(end.lat)
    delta_lat = lat2 - lat1
    delta_lng = math.radians(end.lng - start.lng)
    haversine = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lng / 2) ** 2
    )
    return 2 * earth_radius_km * math.asin(min(1, math.sqrt(haversine)))


def calculate_delivery_fee_centavos(
    *,
    vendor_point: GeoPoint,
    dropoff_point: GeoPoint,
    window_start: datetime,
    zones: list[_ZoneLike],
    rules: dict[str, Any],
    default_base_fee_centavos: int = 6000,
    timezone_name: str = "Asia/Manila",
    prepay_point: GeoPoint | None = None,
) -> int:
    """Apply zone base fee, distance bands, and configured peak-hour surcharge."""
    matched_zone = next((zone for zone in zones if zone.contains(dropoff_point)), None)
    base_fee = (
        matched_zone.base_fee.centavos
        if matched_zone is not None
        else int(rules.get("base_fee_centavos", default_base_fee_centavos))
    )
    distance = distance_km(vendor_point, prepay_point or dropoff_point)
    if prepay_point is not None:
        distance += distance_km(prepay_point, dropoff_point)
    step_km = max(0.1, float(rules.get("distance_step_km", 2)))
    step_fee = max(0, int(rules.get("distance_step_fee_centavos", 0)))
    distance_fee = math.ceil(distance / step_km) * step_fee

    local_start = (
        window_start.replace(tzinfo=ZoneInfo(timezone_name))
        if window_start.tzinfo is None
        else window_start.astimezone(ZoneInfo(timezone_name))
    )
    start_hour = int(rules.get("peak_start_hour", 17))
    end_hour = int(rules.get("peak_end_hour", 20))
    in_peak = (
        start_hour <= local_start.hour < end_hour
        if start_hour < end_hour
        else local_start.hour >= start_hour or local_start.hour < end_hour
    )
    peak_fee = int(rules.get("peak_surcharge_centavos", 0)) if in_peak else 0
    return max(0, base_fee + distance_fee + peak_fee)

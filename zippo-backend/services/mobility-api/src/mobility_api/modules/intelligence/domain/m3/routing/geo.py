"""Geospatial type aliases, safe coercion helpers, and Haversine distance."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from zippo_shared.domain.value_objects import GeoPoint

from mobility_api.modules.intelligence.domain.m3.routing.constants import EARTH_RADIUS_KM

Point = tuple[float, float]
Order = dict[str, Any]
Rider = dict[str, Any]
Assignment = dict[str, Any]
LegFn = Callable[[GeoPoint, GeoPoint], tuple[int, float]]


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_int(value: Any, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def clamp(value: int, lower: int, upper: int) -> int:
    return max(lower, min(value, upper))


def haversine_km(a: Point, b: Point) -> float:
    """Great-circle distance between two lat/lng points."""
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(1.0, max(0.0, h))))

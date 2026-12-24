"""Domain models and DTOs for M3 Delivery Optimizer and VRPTW engine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from zippo_shared.domain.value_objects import GeoPoint


@dataclass(frozen=True, slots=True)
class RouteStop:
    """Single precedence-ordered visit node on a VRPTW route."""

    order_id: UUID | str
    action: str  # "cash_collect" | "pickup" | "dropoff"
    point: GeoPoint
    earliest: datetime
    latest: datetime
    service_seconds: int
    load_delta: int
    priority: int = 0


@dataclass(frozen=True, slots=True)
class ScheduledStop:
    """Simulated timing and cumulative load after visiting a RouteStop."""

    stop: RouteStop
    arrival: datetime
    service_start: datetime
    departure: datetime
    wait_seconds: int
    slack_seconds: int
    load_after: int
    leg_travel_seconds: int
    leg_distance_km: float


@dataclass(frozen=True, slots=True)
class RouteSchedule:
    """Complete VRPTW schedule metrics for a sequence of stops."""

    stops: tuple[ScheduledStop, ...]
    total_travel_seconds: int
    total_wait_seconds: int
    total_duration_seconds: int
    total_distance_km: float
    min_slack_seconds: int


@dataclass(frozen=True, slots=True)
class PlannedRouteStep:
    """A* waypoint or terminal stop step for API/UI consumption."""

    order_id: UUID | str
    action: str  # "route" | "cash_collect" | "pickup" | "dropoff"
    point: GeoPoint
    distance_from_previous_km: float
    estimated_minutes_from_previous: float
    eta: datetime
    wait_seconds: int = 0
    slack_seconds: int = 0
    load_after: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "order_id": self.order_id,
            "action": self.action,
            "lat": self.point.lat,
            "lng": self.point.lng,
            "distance_from_previous_km": round(self.distance_from_previous_km, 3),
            "estimated_minutes_from_previous": round(self.estimated_minutes_from_previous, 2),
            "eta": self.eta.isoformat(),
            "wait_minutes": round(self.wait_seconds / 60.0, 2),
            "slack_minutes": round(self.slack_seconds / 60.0, 2),
            "load_after": self.load_after,
        }

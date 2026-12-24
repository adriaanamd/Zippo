"""Domain models and DTOs for M3 Delivery Optimizer and VRPTW engine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from zippo_shared.domain.value_objects import GeoPoint

from mobility_api.modules.intelligence.domain.m3.routing.constants import (
    DEFAULT_SERVICE_MINUTES,
    DEFAULT_SPEED_KMPH,
)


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


@dataclass(frozen=True, slots=True)
class CandidateRider:
    """Snapshot of an online, verified rider eligible for dispatch."""

    rider_id: UUID | str
    current_point: GeoPoint
    active_load_units: int
    capacity_units: int
    recent_jobs_today: int
    speed_kmph: float = DEFAULT_SPEED_KMPH
    average_rating: float = 0.0
    available: bool = True
    active_stops: tuple[RouteStop, ...] = ()
    shift_end: datetime | None = None
    name: str = ""

    @property
    def has_capacity(self) -> bool:
        return self.active_load_units < self.capacity_units


@dataclass(frozen=True, slots=True)
class DeliveryQuoteRequest:
    vendor_point: GeoPoint
    dropoff_point: GeoPoint
    prep_minutes: int
    window_start: datetime
    window_end: datetime
    now: datetime
    parcel_units: int = 1
    prepay_cash_point: GeoPoint | None = None
    order_id: UUID | str = "quote"
    priority: int = 0
    pickup_window_end: datetime | None = None
    pickup_service_minutes: float = 0.0
    service_minutes: float = DEFAULT_SERVICE_MINUTES


@dataclass(frozen=True, slots=True)
class RiderAssignmentCandidate:
    rider_id: UUID | str
    incremental_seconds: int
    eta_dropoff: datetime
    recent_jobs_today: int
    is_good_match: bool = False
    vrptw_cost: float = 0.0
    wait_seconds: int = 0
    slack_seconds: int = 0
    total_distance_km: float = 0.0
    planned_stops: tuple[RouteStop, ...] = ()
    route_steps: tuple[PlannedRouteStep, ...] = ()


@dataclass(frozen=True, slots=True)
class DeliveryQuoteResult:
    feasible: bool
    recommended_rider: RiderAssignmentCandidate | None
    ranked_riders: list[RiderAssignmentCandidate]
    estimated_dropoff: datetime | None
    reason: str
    method: str = "vrptw_astar_delivery_optimizer"


@dataclass(frozen=True, slots=True)
class BatchRiderRoute:
    """Optimized multi-stop VRPTW + A* route plan for a single rider."""

    rider_id: UUID | str
    rider_name: str
    order_ids: tuple[UUID | str, ...]
    stops: tuple[RouteStop, ...]
    schedule: RouteSchedule
    route_steps: tuple[PlannedRouteStep, ...]


@dataclass(frozen=True, slots=True)
class BatchOptimizationResult:
    """Complete VRPTW batch optimization outcome across orders and riders."""

    routes: tuple[BatchRiderRoute, ...]
    unassigned_order_ids: tuple[UUID | str, ...]
    method: str = "vrptw_astar_delivery_optimizer"

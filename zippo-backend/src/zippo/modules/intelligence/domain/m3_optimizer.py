"""M3: Delivery Optimizer & Promise-Time Feasibility Engine (PRD 7.4).

- Replaces prototype straight-line distance with TravelTimeProvider port.
- Promise-time feasibility: evaluates candidate riders against prep time,
  optional pre-pickup cash stop, and travel times; infeasible slots are rejected.
- Assignment heuristic: filters ETA_dropoff <= window_end, ranks by lowest
  incremental travel time with fairness tie-break on recent job count.
- Respects rider carrying capacity.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from zippo.shared.domain.value_objects import GeoPoint


class TravelTimeProvider(Protocol):
    """Hexagonal outbound port for road-network travel time estimation (PRD 7.4, 9.6)."""

    async def estimate_seconds(self, origin: GeoPoint, destination: GeoPoint) -> int: ...


class RoadFactorTravelTimeAdapter:
    """Deterministic road-network estimator for Olongapo pilot / offline tests.

    Uses Haversine distance * 1.38 urban road winding factor at 24 km/h average
    motorcycle speed plus a 2-minute intersection buffer.
    """

    def __init__(self, *, avg_speed_kmh: float = 24.0, winding_factor: float = 1.38) -> None:
        self._speed_kmh = avg_speed_kmh
        self._winding_factor = winding_factor

    async def estimate_seconds(self, origin: GeoPoint, destination: GeoPoint) -> int:
        road_km = origin.haversine_km(destination) * self._winding_factor
        travel_seconds = int((road_km / self._speed_kmh) * 3600)
        return max(180, travel_seconds + 120)


@dataclass(frozen=True, slots=True)
class CandidateRider:
    """Snapshot of an online, verified rider eligible for dispatch."""

    rider_id: UUID
    current_point: GeoPoint
    active_load_units: int
    capacity_units: int
    recent_jobs_today: int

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


@dataclass(frozen=True, slots=True)
class RiderAssignmentCandidate:
    rider_id: UUID
    incremental_seconds: int
    eta_dropoff: datetime
    recent_jobs_today: int


@dataclass(frozen=True, slots=True)
class DeliveryQuoteResult:
    feasible: bool
    recommended_rider: RiderAssignmentCandidate | None
    ranked_riders: list[RiderAssignmentCandidate]
    estimated_dropoff: datetime | None
    reason: str


class DeliveryOptimizer:
    """Pure domain/application optimizer using TravelTimeProvider port."""

    def __init__(self, travel_times: TravelTimeProvider) -> None:
        self._travel_times = travel_times

    async def evaluate_window(
        self,
        *,
        request: DeliveryQuoteRequest,
        riders: list[CandidateRider],
    ) -> DeliveryQuoteResult:
        prep_ready_at = request.now + timedelta(minutes=request.prep_minutes)
        leg_vendor_to_dropoff = await self._travel_times.estimate_seconds(
            request.vendor_point,
            request.dropoff_point,
        )

        feasible_riders: list[RiderAssignmentCandidate] = []
        for rider in riders:
            if rider.active_load_units + request.parcel_units > rider.capacity_units:
                continue

            if request.prepay_cash_point is not None:
                # FR-PAY-04 / M3: pre-pickup cash collection stop included in route feasibility
                to_payer = await self._travel_times.estimate_seconds(
                    rider.current_point,
                    request.prepay_cash_point,
                )
                payer_to_vendor = await self._travel_times.estimate_seconds(
                    request.prepay_cash_point,
                    request.vendor_point,
                )
                to_vendor_sec = to_payer + 180 + payer_to_vendor
            else:
                to_vendor_sec = await self._travel_times.estimate_seconds(
                    rider.current_point,
                    request.vendor_point,
                )

            rider_at_vendor = request.now + timedelta(seconds=to_vendor_sec)
            pickup_at = max(rider_at_vendor, prep_ready_at)
            eta_dropoff = pickup_at + timedelta(seconds=leg_vendor_to_dropoff)
            if eta_dropoff <= request.window_end:
                incremental = to_vendor_sec + leg_vendor_to_dropoff
                feasible_riders.append(
                    RiderAssignmentCandidate(
                        rider_id=rider.rider_id,
                        incremental_seconds=incremental,
                        eta_dropoff=eta_dropoff,
                        recent_jobs_today=rider.recent_jobs_today,
                    )
                )

        if not feasible_riders:
            return DeliveryQuoteResult(
                feasible=False,
                recommended_rider=None,
                ranked_riders=[],
                estimated_dropoff=None,
                reason="No rider with capacity can meet the requested delivery window",
            )

        # Lowest incremental travel time, tie-break on fairness of recent job distribution
        feasible_riders.sort(
            key=lambda r: (r.incremental_seconds, r.recent_jobs_today, str(r.rider_id))
        )
        best = feasible_riders[0]
        return DeliveryQuoteResult(
            feasible=True,
            recommended_rider=best,
            ranked_riders=feasible_riders,
            estimated_dropoff=best.eta_dropoff,
            reason=f"{len(feasible_riders)} feasible riders available",
        )

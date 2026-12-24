"""Hexagonal TravelTimeProvider port and road-network adapters for M3."""

from __future__ import annotations

from typing import Protocol

from zippo_shared.domain.value_objects import GeoPoint

from mobility_api.modules.intelligence.domain.m3.routing.astar import astar_path, path_distance_km
from mobility_api.modules.intelligence.domain.m3.routing.constants import (
    DEFAULT_SPEED_KMPH,
    DEFAULT_TRAFFIC_MULTIPLIER,
)
from mobility_api.modules.intelligence.domain.m3.scoring.heuristics import estimate_minutes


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


class AStarTravelTimeAdapter:
    """TravelTimeProvider combining local-grid A* path distance with traffic & speed."""

    def __init__(
        self,
        *,
        avg_speed_kmh: float = DEFAULT_SPEED_KMPH,
        traffic_multiplier: float = DEFAULT_TRAFFIC_MULTIPLIER,
        service_minutes: float = 0.0,
        min_seconds: int = 60,
    ) -> None:
        self._speed_kmh = max(avg_speed_kmh, 1.0)
        self._traffic_multiplier = max(traffic_multiplier, 0.1)
        self._service_minutes = max(service_minutes, 0.0)
        self._min_seconds = max(min_seconds, 0)

    def estimate_leg_sync(self, origin: GeoPoint, destination: GeoPoint) -> tuple[int, float]:
        """Compute (travel_seconds, astar_distance_km) synchronously."""
        path = astar_path((origin.lat, origin.lng), (destination.lat, destination.lng))
        dist_km = path_distance_km(path)
        minutes = estimate_minutes(
            dist_km,
            speed_kmph=self._speed_kmh,
            traffic_multiplier=self._traffic_multiplier,
            service_minutes=self._service_minutes,
        )
        seconds = (
            0
            if origin == destination and self._service_minutes == 0
            else int(round(minutes * 60.0))
        )
        return max(self._min_seconds, seconds), dist_km

    async def estimate_seconds(self, origin: GeoPoint, destination: GeoPoint) -> int:
        seconds, _ = self.estimate_leg_sync(origin, destination)
        return seconds

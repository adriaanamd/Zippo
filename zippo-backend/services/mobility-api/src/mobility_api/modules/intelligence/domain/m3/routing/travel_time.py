"""Hexagonal TravelTimeProvider port and road-network adapters for M3."""

from __future__ import annotations

from typing import Protocol

from zippo_shared.domain.value_objects import GeoPoint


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

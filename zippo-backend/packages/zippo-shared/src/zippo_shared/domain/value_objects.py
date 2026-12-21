"""Shared kernel value objects: Money (centavos), UUIDv7, GeoPoint, TimeWindow."""

from __future__ import annotations

import math
import os
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID


def uuid7() -> UUID:
    """Generate a time-ordered UUIDv7 per RFC 9562 (PRD 9.3)."""
    timestamp_ms = time.time_ns() // 1_000_000
    rand_bytes = os.urandom(10)
    rand_a = int.from_bytes(rand_bytes[:2], "big") & 0x0FFF
    rand_b = int.from_bytes(rand_bytes[2:], "big") & 0x3FFFFFFFFFFFFFFF

    value = (timestamp_ms & 0xFFFFFFFFFFFF) << 80
    value |= 0x7 << 76
    value |= rand_a << 64
    value |= 0b10 << 62
    value |= rand_b
    return UUID(int=value)


@dataclass(frozen=True, slots=True)
class Money:
    """Monetary value stored strictly as integer centavos (PHP) per PRD 9.3."""

    centavos: int
    currency: str = "PHP"

    def __post_init__(self) -> None:
        if not isinstance(self.centavos, int) or isinstance(self.centavos, bool):
            raise ValueError("Money.centavos must be an integer")
        if self.currency != "PHP":
            raise ValueError(f"Unsupported currency '{self.currency}'; only PHP is supported")

    @classmethod
    def from_pesos(cls, pesos: int | float) -> Money:
        """Convert whole or decimal PHP pesos to exact integer centavos."""
        return cls(centavos=round(pesos * 100))

    @classmethod
    def zero(cls) -> Money:
        """Return zero PHP."""
        return cls(centavos=0)

    @property
    def pesos(self) -> float:
        """Return value in decimal pesos for display."""
        return self.centavos / 100.0

    def __add__(self, other: Money) -> Money:
        self._assert_same_currency(other)
        return Money(centavos=self.centavos + other.centavos, currency=self.currency)

    def __sub__(self, other: Money) -> Money:
        self._assert_same_currency(other)
        return Money(centavos=self.centavos - other.centavos, currency=self.currency)

    def __mul__(self, factor: int) -> Money:
        if not isinstance(factor, int) or isinstance(factor, bool):
            raise ValueError("Money multiplication factor must be an integer")
        return Money(centavos=self.centavos * factor, currency=self.currency)

    def __lt__(self, other: Money) -> bool:
        self._assert_same_currency(other)
        return self.centavos < other.centavos

    def __le__(self, other: Money) -> bool:
        self._assert_same_currency(other)
        return self.centavos <= other.centavos

    def __gt__(self, other: Money) -> bool:
        self._assert_same_currency(other)
        return self.centavos > other.centavos

    def __ge__(self, other: Money) -> bool:
        self._assert_same_currency(other)
        return self.centavos >= other.centavos

    def percentage_bps(self, bps: int) -> Money:
        """Compute basis-point share rounded half-up to nearest centavo."""
        if bps < 0:
            raise ValueError("Basis points cannot be negative")
        return Money(centavos=(self.centavos * bps + 5000) // 10_000, currency=self.currency)

    def _assert_same_currency(self, other: Money) -> None:
        if not isinstance(other, Money) or other.currency != self.currency:
            raise ValueError("Currency mismatch in Money operation")


@dataclass(frozen=True, slots=True)
class GeoPoint:
    """WGS84 latitude/longitude coordinate pair."""

    lat: float
    lng: float

    def __post_init__(self) -> None:
        if not (-90.0 <= self.lat <= 90.0):
            raise ValueError(f"Invalid latitude {self.lat}")
        if not (-180.0 <= self.lng <= 180.0):
            raise ValueError(f"Invalid longitude {self.lng}")

    def haversine_km(self, other: GeoPoint) -> float:
        """Great-circle distance in kilometers between two coordinates."""
        earth_radius_km = 6371.0
        dlat = math.radians(other.lat - self.lat)
        dlng = math.radians(other.lng - self.lng)
        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(math.radians(self.lat))
            * math.cos(math.radians(other.lat))
            * math.sin(dlng / 2) ** 2
        )
        return 2 * earth_radius_km * math.asin(math.sqrt(a))


@dataclass(frozen=True, slots=True)
class TimeWindow:
    """UTC delivery or shift window with start < end invariant."""

    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        if self.start.tzinfo is None or self.end.tzinfo is None:
            raise ValueError("TimeWindow datetimes must be timezone-aware (UTC)")
        if self.end <= self.start:
            raise ValueError("TimeWindow end must be strictly after start")

    @property
    def duration_minutes(self) -> int:
        """Length of the window in whole minutes."""
        return int((self.end - self.start).total_seconds() // 60)

    def contains(self, moment: datetime) -> bool:
        """Return True if moment lies within [start, end]."""
        utc_moment = (
            moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)
        )
        return self.start <= utc_moment <= self.end

    def overlaps(self, other: TimeWindow) -> bool:
        """Return True if two windows intersect."""
        return self.start < other.end and other.start < self.end

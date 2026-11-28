"""System clock and UUIDv7 generator adapters."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from zippo.shared.domain.value_objects import uuid7


class SystemClock:
    """UTC wall-clock adapter."""

    def now(self) -> datetime:
        return datetime.now(UTC)


class FixedClock:
    """Deterministic clock adapter for unit tests."""

    def __init__(self, fixed_now: datetime) -> None:
        self._now = fixed_now

    def now(self) -> datetime:
        return self._now

    def advance(self, seconds: int) -> None:
        self._now = self._now + timedelta(seconds=seconds)


class Uuid7Generator:
    """UUIDv7 generator adapter."""

    def next_id(self) -> UUID:
        return uuid7()

"""Domain events base class and event bus contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from zippo.shared.domain.value_objects import uuid7


@dataclass(frozen=True, kw_only=True)
class DomainEvent:
    """Base domain event emitted by aggregates after state mutations."""

    event_id: UUID = field(default_factory=uuid7)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    event_type: str = ""
    aggregate_id: UUID | None = None
    payload: dict[str, Any] = field(default_factory=dict)

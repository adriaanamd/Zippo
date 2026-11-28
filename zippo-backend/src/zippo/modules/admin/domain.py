"""Admin domain entities, audit logs, config versions, feature flags, and fairness metrics."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class AuditLogEntry:
    """PRD FR-ADM-06: every admin action writes actor, timestamp, before/after values."""

    id: UUID
    actor_id: UUID | None
    action: str
    target_type: str
    target_id: str
    before_state: dict[str, Any] | None
    after_state: dict[str, Any] | None
    created_at: datetime


@dataclass(frozen=True, slots=True)
class ConfigVersion:
    id: UUID
    version_tag: str
    payload: dict[str, Any]
    created_by: UUID | None
    created_at: datetime


@dataclass
class FeatureFlag:
    key: str
    enabled: bool
    payload: dict[str, Any] = field(default_factory=dict)
    updated_at: datetime | None = None


def compute_gini(counts: list[int]) -> float:
    """Compute Gini coefficient in [0, 1] for vendor recommendation exposure (PRD 3.3, 7.7)."""
    if not counts or all(c == 0 for c in counts):
        return 0.0
    sorted_vals = sorted(counts)
    n = len(sorted_vals)
    total = sum(sorted_vals)
    weighted_sum = sum((2 * (idx + 1) - n - 1) * val for idx, val in enumerate(sorted_vals))
    return round(weighted_sum / (n * total), 4)


class AuditLogRepository(Protocol):
    async def append(self, entry: AuditLogEntry) -> None: ...

    async def list_recent(self, *, limit: int = 100) -> list[AuditLogEntry]: ...


class ConfigVersionRepository(Protocol):
    async def list_versions(self) -> list[ConfigVersion]: ...

    async def get_latest(self) -> ConfigVersion | None: ...

    async def save(self, cfg: ConfigVersion) -> None: ...


class FeatureFlagRepository(Protocol):
    async def list_all(self) -> list[FeatureFlag]: ...

    async def save(self, flag: FeatureFlag) -> None: ...

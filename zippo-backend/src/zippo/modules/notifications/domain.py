"""Notifications domain & ports (FR-NOT-01..03)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any, Protocol
from uuid import UUID


class NotificationChannel(StrEnum):
    PUSH = "push"
    SMS = "sms"
    EMAIL = "email"
    OPS_CALL = "ops_call"


class NotificationStatus(StrEnum):
    QUEUED = "queued"
    DELIVERED = "delivered"
    RETRYING = "retrying"
    SUPPRESSED_OPT_OUT = "suppressed_opt_out"


@dataclass
class NotificationRecord:
    id: UUID
    user_id: UUID
    channel: NotificationChannel
    template: str
    status: NotificationStatus
    payload: dict[str, Any] = field(default_factory=dict)
    created_at: datetime | None = None


@dataclass
class BackgroundJob:
    id: UUID
    job_type: str
    payload: dict[str, Any]
    dedupe_key: str | None
    status: str
    attempts: int
    run_at: datetime
    last_error: str | None = None


class NotificationSenderPort(Protocol):
    async def send(
        self,
        *,
        user_id: UUID,
        channel: NotificationChannel,
        template: str,
        payload: dict[str, Any],
    ) -> bool: ...


class NotificationRepository(Protocol):
    async def save(self, record: NotificationRecord) -> None: ...

    async def list_recent(self, *, limit: int = 50) -> list[NotificationRecord]: ...

    async def is_opted_out(self, *, user_id: UUID, purpose: str) -> bool: ...

    async def set_opt_out(self, *, user_id: UUID, purpose: str, opted_out: bool) -> None: ...


class JobQueuePort(Protocol):
    async def enqueue(
        self,
        *,
        job_type: str,
        payload: dict[str, Any],
        dedupe_key: str | None = None,
        run_at: datetime | None = None,
    ) -> BackgroundJob: ...

    async def claim_next_due(self) -> BackgroundJob | None: ...

    async def mark_done(self, job_id: UUID) -> None: ...

    async def mark_failed(self, job_id: UUID, error: str) -> None: ...

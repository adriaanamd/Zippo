"""PostgreSQL transactional outbox for broker-free cross-service events."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import JSON, DateTime, Integer, String, Text, Uuid, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from zippo_shared.application.events import DomainEvent
from zippo_shared.domain.value_objects import uuid7
from zippo_shared.infrastructure.database import Base

MAX_OUTBOX_ATTEMPTS = 5


class OutboxEventORM(Base):
    """Durable outbox row owned by the `worker` schema in PostgreSQL."""

    __tablename__ = "outbox_events"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    event_type: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    aggregate_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True, index=True)
    source_service: Mapped[str] = mapped_column(String(64), default="zippo-api", nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


@dataclass(frozen=True, slots=True)
class OutboxRecord:
    """Domain view of a claimed outbox event."""

    id: UUID
    event_type: str
    aggregate_id: UUID | None
    source_service: str
    payload: dict[str, Any]
    attempts: int


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


class PostgresOutboxPublisher:
    """Persists domain events into `outbox_events` for asynchronous relay by the worker."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        source_service: str,
    ) -> None:
        self._session_factory = session_factory
        self._source_service = source_service

    async def enqueue_event(self, event: DomainEvent) -> None:
        now = _utc(event.occurred_at)
        async with self._session_factory() as session:
            session.add(
                OutboxEventORM(
                    id=event.event_id or uuid7(),
                    event_type=event.event_type,
                    aggregate_id=event.aggregate_id,
                    source_service=self._source_service,
                    payload=dict(event.payload or {}),
                    status="pending",
                    attempts=0,
                    available_at=now,
                    created_at=now,
                )
            )
            await session.commit()


class PostgresOutboxRelay:
    """Claims and resolves outbox rows using PostgreSQL `FOR UPDATE SKIP LOCKED`."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def claim_next_pending(self) -> OutboxRecord | None:
        now = datetime.now(UTC)
        stmt = (
            select(OutboxEventORM)
            .where(OutboxEventORM.status == "pending", OutboxEventORM.available_at <= now)
            .order_by(OutboxEventORM.available_at.asc(), OutboxEventORM.created_at.asc())
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None
        row.status = "processing"
        row.attempts += 1
        await self._session.flush()
        return OutboxRecord(
            id=row.id,
            event_type=row.event_type,
            aggregate_id=row.aggregate_id,
            source_service=row.source_service,
            payload=dict(row.payload or {}),
            attempts=row.attempts,
        )

    async def mark_published(self, outbox_id: UUID) -> None:
        row = await self._session.get(OutboxEventORM, outbox_id)
        if row is not None:
            row.status = "published"
            row.published_at = datetime.now(UTC)
            row.last_error = None
            await self._session.flush()

    async def mark_failed(self, outbox_id: UUID, error: str) -> None:
        row = await self._session.get(OutboxEventORM, outbox_id)
        if row is not None:
            row.last_error = error[:2000]
            if row.attempts >= MAX_OUTBOX_ATTEMPTS:
                row.status = "dead_letter"
            else:
                row.status = "pending"
                backoff_seconds = min(300, 5 * (2 ** max(0, row.attempts - 1)))
                row.available_at = datetime.now(UTC) + timedelta(seconds=backoff_seconds)
            await self._session.flush()

"""Shared worker-schema ORM models & job/notification enqueueing primitives."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, Uuid, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from zippo_shared.application.ports import Clock, IdGenerator
from zippo_shared.domain.enums import NotificationChannel, NotificationStatus
from zippo_shared.domain.value_objects import uuid7
from zippo_shared.infrastructure.database import Base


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


class JobORM(Base):
    __tablename__ = "jobs"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    job_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    dedupe_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False, index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)


class NotificationORM(Base):
    __tablename__ = "notifications"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    channel: Mapped[str] = mapped_column(String(32), nullable=False)
    template: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ConsentORM(Base):
    __tablename__ = "consents"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(64), nullable=False)
    granted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


class PostgresJobQueueAdapter:
    """Postgres-backed job queue using FOR UPDATE SKIP LOCKED (PRD 9.3)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def enqueue(
        self,
        *,
        job_type: str,
        payload: dict[str, Any],
        dedupe_key: str | None = None,
        run_at: datetime | None = None,
    ) -> BackgroundJob:
        if dedupe_key:
            stmt = select(JobORM).where(JobORM.dedupe_key == dedupe_key)
            existing = (await self._session.execute(stmt)).scalar_one_or_none()
            if existing is not None:
                return self._to_domain(existing)

        row = JobORM(
            id=uuid7(),
            job_type=job_type,
            payload=payload,
            dedupe_key=dedupe_key,
            status="queued",
            attempts=0,
            run_at=run_at or datetime.now(UTC),
        )
        self._session.add(row)
        await self._session.flush()
        return self._to_domain(row)

    async def claim_next_due(self) -> BackgroundJob | None:
        now = datetime.now(UTC)
        stmt = (
            select(JobORM)
            .where(JobORM.status == "queued", JobORM.run_at <= now)
            .order_by(JobORM.run_at.asc())
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None
        row.status = "running"
        row.locked_at = now
        row.attempts += 1
        await self._session.flush()
        return self._to_domain(row)

    async def mark_done(self, job_id: UUID) -> None:
        row = await self._session.get(JobORM, job_id)
        if row is not None:
            row.status = "done"
            await self._session.flush()

    async def mark_failed(self, job_id: UUID, error: str) -> None:
        row = await self._session.get(JobORM, job_id)
        if row is not None:
            row.status = "failed" if row.attempts >= 3 else "queued"
            row.last_error = error
            await self._session.flush()

    @staticmethod
    def _to_domain(row: JobORM) -> BackgroundJob:
        return BackgroundJob(
            id=row.id,
            job_type=row.job_type,
            payload=dict(row.payload or {}),
            dedupe_key=row.dedupe_key,
            status=row.status,
            attempts=row.attempts,
            run_at=_utc(row.run_at),
            last_error=row.last_error,
        )


class SqlAlchemyNotificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, record: NotificationRecord) -> None:
        self._session.add(
            NotificationORM(
                id=record.id,
                user_id=record.user_id,
                channel=record.channel.value,
                template=record.template,
                status=record.status.value,
                payload=record.payload,
                created_at=record.created_at or datetime.now(UTC),
            )
        )
        await self._session.flush()

    async def list_recent(self, *, limit: int = 50) -> list[NotificationRecord]:
        stmt = select(NotificationORM).order_by(NotificationORM.created_at.desc()).limit(limit)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            NotificationRecord(
                id=r.id,
                user_id=r.user_id,
                channel=NotificationChannel(r.channel),
                template=r.template,
                status=NotificationStatus(r.status),
                payload=dict(r.payload or {}),
                created_at=_utc(r.created_at),
            )
            for r in rows
        ]

    async def is_opted_out(self, *, user_id: UUID, purpose: str) -> bool:
        stmt = (
            select(ConsentORM)
            .where(ConsentORM.user_id == user_id, ConsentORM.purpose == purpose)
            .order_by(ConsentORM.recorded_at.desc())
            .limit(1)
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return row is not None and not row.granted

    async def set_opt_out(self, *, user_id: UUID, purpose: str, opted_out: bool) -> None:
        self._session.add(
            ConsentORM(
                id=uuid7(),
                user_id=user_id,
                purpose=purpose,
                granted=not opted_out,
                recorded_at=datetime.now(UTC),
            )
        )
        await self._session.flush()


class StubNotificationSender:
    """In-memory / staging notification transport supporting simulated channel failures."""

    def __init__(self, *, failing_channels: set[NotificationChannel] | None = None) -> None:
        self.failing_channels = failing_channels or set()
        self.sent: list[tuple[UUID, NotificationChannel, str]] = []

    async def send(
        self,
        *,
        user_id: UUID,
        channel: NotificationChannel,
        template: str,
        payload: dict[str, Any],
    ) -> bool:
        if channel in self.failing_channels:
            return False
        self.sent.append((user_id, channel, template))
        return True


class NotificationEnqueueClient:
    """Lightweight helper for services to persist alerts & queue jobs into `worker` schema."""

    def __init__(
        self,
        *,
        repo: SqlAlchemyNotificationRepository,
        sender: NotificationSenderPort,
        jobs: PostgresJobQueueAdapter,
        clock: Clock,
        ids: IdGenerator,
    ) -> None:
        self._repo = repo
        self._sender = sender
        self._jobs = jobs
        self._clock = clock
        self._ids = ids

    async def send_transactional(
        self,
        *,
        user_id: UUID,
        channel: NotificationChannel,
        template: str,
        payload: dict[str, Any],
    ) -> NotificationRecord:
        ok = await self._sender.send(
            user_id=user_id,
            channel=channel,
            template=template,
            payload=payload,
        )
        rec = NotificationRecord(
            id=self._ids.next_id(),
            user_id=user_id,
            channel=channel,
            template=template,
            status=NotificationStatus.DELIVERED if ok else NotificationStatus.RETRYING,
            payload=payload,
            created_at=self._clock.now(),
        )
        await self._repo.save(rec)
        return rec

    async def send_vendor_order_alert_with_escalation(
        self,
        *,
        vendor_owner_id: UUID,
        order_id: UUID,
    ) -> list[NotificationRecord]:
        records: list[NotificationRecord] = []
        for channel in (
            NotificationChannel.PUSH,
            NotificationChannel.SMS,
            NotificationChannel.OPS_CALL,
        ):
            rec = await self.send_transactional(
                user_id=vendor_owner_id,
                channel=channel,
                template="vendor.new_order_alert",
                payload={"order_id": str(order_id)},
            )
            records.append(rec)
            if rec.status == NotificationStatus.DELIVERED:
                break
        return records

    async def enqueue_notification_job(
        self,
        *,
        user_id: UUID,
        channel: NotificationChannel,
        template: str,
        payload: dict[str, Any],
        dedupe_key: str | None = None,
    ) -> BackgroundJob:
        return await self._jobs.enqueue(
            job_type="notification.send",
            payload={
                "user_id": str(user_id),
                "channel": channel.value,
                "template": template,
                "data": payload,
            },
            dedupe_key=dedupe_key,
        )

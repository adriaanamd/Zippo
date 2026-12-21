"""SQLAlchemy ORM models and repository adapters for admin audit logs, configs, and flags."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, Uuid, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from core_api.modules.admin.domain import AuditLogEntry, ConfigVersion, FeatureFlag
from zippo_shared.infrastructure.database import Base


class ConfigVersionORM(Base):
    __tablename__ = "config_versions"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    version_tag: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class FeatureFlagORM(Base):
    __tablename__ = "feature_flags"

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AuditLogORM(Base):
    __tablename__ = "audit_log"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    actor_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    target_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[str] = mapped_column(String(128), nullable=False)
    before_state: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    after_state: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


class SqlAlchemyAuditLogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def append(self, entry: AuditLogEntry) -> None:
        self._session.add(
            AuditLogORM(
                id=entry.id,
                actor_id=entry.actor_id,
                action=entry.action,
                target_type=entry.target_type,
                target_id=entry.target_id,
                before_state=entry.before_state,
                after_state=entry.after_state,
                created_at=entry.created_at,
            )
        )
        await self._session.flush()

    async def list_recent(self, *, limit: int = 100) -> list[AuditLogEntry]:
        stmt = select(AuditLogORM).order_by(AuditLogORM.created_at.desc()).limit(limit)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            AuditLogEntry(
                id=r.id,
                actor_id=r.actor_id,
                action=r.action,
                target_type=r.target_type,
                target_id=r.target_id,
                before_state=r.before_state,
                after_state=r.after_state,
                created_at=_utc(r.created_at),
            )
            for r in rows
        ]


class SqlAlchemyConfigVersionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_versions(self) -> list[ConfigVersion]:
        stmt = select(ConfigVersionORM).order_by(ConfigVersionORM.created_at.desc())
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def get_latest(self) -> ConfigVersion | None:
        stmt = select(ConfigVersionORM).order_by(ConfigVersionORM.created_at.desc()).limit(1)
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return self._to_domain(row) if row else None

    async def save(self, cfg: ConfigVersion) -> None:
        self._session.add(
            ConfigVersionORM(
                id=cfg.id,
                version_tag=cfg.version_tag,
                payload=cfg.payload,
                created_by=cfg.created_by,
                created_at=cfg.created_at,
            )
        )
        await self._session.flush()

    @staticmethod
    def _to_domain(row: ConfigVersionORM) -> ConfigVersion:
        return ConfigVersion(
            id=row.id,
            version_tag=row.version_tag,
            payload=dict(row.payload or {}),
            created_by=row.created_by,
            created_at=_utc(row.created_at),
        )


async def load_active_config_payload(session: AsyncSession) -> tuple[str | None, dict[str, Any]]:
    """Return the latest published runtime configuration and its version tag."""
    config = await SqlAlchemyConfigVersionRepository(session).get_latest()
    if config is None:
        return None, {}
    return config.version_tag, dict(config.payload)


class SqlAlchemyFeatureFlagRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_all(self) -> list[FeatureFlag]:
        rows = (await self._session.execute(select(FeatureFlagORM))).scalars().all()
        return [
            FeatureFlag(
                key=r.key,
                enabled=r.enabled,
                payload=dict(r.payload or {}),
                updated_at=_utc(r.updated_at),
            )
            for r in rows
        ]

    async def save(self, flag: FeatureFlag) -> None:
        row = await self._session.get(FeatureFlagORM, flag.key)
        now = flag.updated_at or datetime.now(UTC)
        if row is None:
            self._session.add(
                FeatureFlagORM(
                    key=flag.key,
                    enabled=flag.enabled,
                    payload=flag.payload,
                    updated_at=now,
                )
            )
        else:
            row.enabled = flag.enabled
            row.payload = flag.payload
            row.updated_at = now
        await self._session.flush()

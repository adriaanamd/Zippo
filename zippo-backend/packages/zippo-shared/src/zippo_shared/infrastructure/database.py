"""Async SQLAlchemy engine, session factory, ORM base, and Postgres RLS context helpers."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from sqlalchemy import MetaData, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Shared SQLAlchemy declarative base with deterministic constraint naming."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def build_engine(
    database_url: str,
    *,
    echo: bool = False,
    search_path: str | None = None,
) -> AsyncEngine:
    """Create an async SQLAlchemy engine for PostgreSQL or SQLite test runs."""
    kwargs: dict[str, object] = {"echo": echo, "future": True}
    if database_url.startswith("postgresql"):
        kwargs["pool_pre_ping"] = True
        kwargs["pool_size"] = 5
        kwargs["max_overflow"] = 5
        if search_path:
            cleaned = ",".join(part.strip() for part in search_path.split(",") if part.strip())
            if cleaned:
                kwargs["connect_args"] = {"options": f"-csearch_path={cleaned}"}
    return create_async_engine(database_url, **kwargs)


def build_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create an async session factory bound to the given engine."""
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def apply_rls_context(
    session: AsyncSession,
    *,
    user_id: UUID | None,
    roles: list[str] | tuple[str, ...],
) -> None:
    """Set transaction-local PostgreSQL RLS session variables (PRD 7.1 / 9.3).

    No-op on non-PostgreSQL engines (e.g. SQLite in unit/API contract tests).
    """
    bind = session.get_bind()
    if bind is None or bind.dialect.name != "postgresql":
        return
    uid = str(user_id) if user_id else ""
    roles_csv = ",".join(sorted(set(roles)))
    await session.execute(
        text("SELECT set_config('app.current_user_id', :uid, true)"),
        {"uid": uid},
    )
    await session.execute(
        text("SELECT set_config('app.current_roles', :roles, true)"),
        {"roles": roles_csv},
    )


class SqlAlchemyUnitOfWork:
    """UnitOfWork adapter wrapping an SQLAlchemy AsyncSession."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def commit(self) -> None:
        await self.session.commit()

    async def rollback(self) -> None:
        await self.session.rollback()


@asynccontextmanager
async def session_scope(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    """Provide a transactional AsyncSession scope with automatic rollback on error."""
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise

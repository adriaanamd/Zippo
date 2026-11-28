"""Tests for async database engine, session scope, and RLS helper."""

import pytest
from sqlalchemy import text

from zippo.shared.domain.value_objects import uuid7
from zippo.shared.infrastructure.database import (
    SqlAlchemyUnitOfWork,
    apply_rls_context,
    build_engine,
    build_session_factory,
    session_scope,
)


@pytest.mark.asyncio
async def test_session_scope_and_rls_noop_on_sqlite() -> None:
    engine = build_engine("sqlite+aiosqlite:///:memory:")
    factory = build_session_factory(engine)
    async with session_scope(factory) as session:
        await apply_rls_context(session, user_id=uuid7(), roles=["buyer"])
        res = await session.execute(text("SELECT 1"))
        assert res.scalar_one() == 1
        uow = SqlAlchemyUnitOfWork(session)
        await uow.commit()
    await engine.dispose()

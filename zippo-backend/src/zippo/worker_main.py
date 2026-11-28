"""Background worker process pulling jobs from Postgres via FOR UPDATE SKIP LOCKED (PRD 9.1)."""

from __future__ import annotations

import asyncio
import logging

from zippo.config import get_settings
from zippo.modules.notifications.application import NotificationService
from zippo.modules.notifications.infrastructure import (
    PostgresJobQueueAdapter,
    SqlAlchemyNotificationRepository,
    StubNotificationSender,
)
from zippo.shared.infrastructure.database import build_engine, build_session_factory, session_scope
from zippo.shared.infrastructure.system_clock import SystemClock, Uuid7Generator

logger = logging.getLogger("zippo.worker")


async def run_worker_once() -> int:
    """Process all due queued jobs once; returns count processed."""
    settings = get_settings()
    engine = build_engine(settings.database_url, echo=settings.database_echo)
    factory = build_session_factory(engine)
    sender = StubNotificationSender()
    processed = 0
    try:
        while True:
            async with session_scope(factory) as session:
                svc = NotificationService(
                    repo=SqlAlchemyNotificationRepository(session),
                    sender=sender,
                    jobs=PostgresJobQueueAdapter(session),
                    clock=SystemClock(),
                    ids=Uuid7Generator(),
                )
                did_work = await svc.process_next_job()
                if not did_work:
                    break
                processed += 1
    finally:
        await engine.dispose()
    return processed


async def run_worker_loop(*, poll_interval_seconds: float = 2.0) -> None:
    """Continuous worker loop for container execution."""
    logger.info("Starting ZIPPO background job worker")
    while True:
        count = await run_worker_once()
        if count == 0:
            await asyncio.sleep(poll_interval_seconds)


if __name__ == "__main__":
    asyncio.run(run_worker_loop())

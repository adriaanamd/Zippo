"""Background worker process pulling jobs from Postgres via FOR UPDATE SKIP LOCKED (PRD 9.1)."""

from __future__ import annotations

import asyncio
import logging

from zippo.config import get_settings
from zippo.modules.admin.infrastructure import load_active_config_payload
from zippo.modules.dispatch.application.coordinator import run_dispatch_and_late_risk_sweep
from zippo.modules.dispatch.application.use_cases import DispatchService
from zippo.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyDeliveryAssignmentRepository,
    SqlAlchemyDispatchOfferRepository,
    SqlAlchemyRiderDocumentRepository,
    SqlAlchemyRiderLocationRepository,
    SqlAlchemyRiderRepository,
    SqlAlchemyRiderShiftRepository,
    SqlAlchemyServiceZoneRepository,
)
from zippo.modules.intelligence.domain.m3_optimizer import RoadFactorTravelTimeAdapter
from zippo.modules.notifications.application import NotificationService
from zippo.modules.notifications.infrastructure import (
    PostgresJobQueueAdapter,
    SqlAlchemyNotificationRepository,
    StubNotificationSender,
)
from zippo.shared.infrastructure.database import build_engine, build_session_factory, session_scope
from zippo.shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo.shared.infrastructure.system_clock import SystemClock, Uuid7Generator

logger = logging.getLogger("zippo.worker")


async def run_dispatch_sweep_once() -> dict[str, int]:
    """Expire stale rider offers, cascade to next feasible rider, and check late-risk orders."""
    settings = get_settings()
    engine = build_engine(settings.database_url, echo=settings.database_echo)
    factory = build_session_factory(engine)
    try:
        async with session_scope(factory) as session:
            _, config = await load_active_config_payload(session)
            dispatch_svc = DispatchService(
                riders=SqlAlchemyRiderRepository(session),
                rider_docs=SqlAlchemyRiderDocumentRepository(session),
                shifts=SqlAlchemyRiderShiftRepository(session),
                locations=SqlAlchemyRiderLocationRepository(session),
                zones=SqlAlchemyServiceZoneRepository(session),
                offers=SqlAlchemyDispatchOfferRepository(session),
                assignments=SqlAlchemyDeliveryAssignmentRepository(session),
                travel_times=RoadFactorTravelTimeAdapter(),
                clock=SystemClock(),
                ids=Uuid7Generator(),
                events=InMemoryEventBus(),
                offer_timeout_seconds=int(
                    config.get("offer_timeout_seconds", settings.rider_offer_timeout_seconds)
                ),
                late_slack_threshold_seconds=settings.late_risk_slack_threshold_seconds,
            )
            notifier = NotificationService(
                repo=SqlAlchemyNotificationRepository(session),
                sender=StubNotificationSender(),
                jobs=PostgresJobQueueAdapter(session),
                clock=SystemClock(),
                ids=Uuid7Generator(),
            )
            return await run_dispatch_and_late_risk_sweep(
                session, dispatch_svc, notifier=notifier
            )
    finally:
        await engine.dispose()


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
    """Continuous worker loop for notifications, offer expiry cascade, and late-risk monitor."""
    logger.info("Starting ZIPPO background job worker")
    ticks = 0
    while True:
        count = await run_worker_once()
        ticks += 1
        # Run offer-expiry cascade & late-risk check roughly every 15s
        if ticks % 8 == 0:
            await run_dispatch_sweep_once()
        if count == 0:
            await asyncio.sleep(poll_interval_seconds)


if __name__ == "__main__":
    asyncio.run(run_worker_loop())

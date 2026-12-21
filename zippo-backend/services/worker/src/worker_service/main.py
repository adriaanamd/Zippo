"""Worker microservice: SKIP LOCKED jobs, outbox relay, and HTTP sweep scheduler."""

from __future__ import annotations

import asyncio
import logging

from worker_service.notifications.application import NotificationService
from worker_service.notifications.infrastructure import (
    PostgresJobQueueAdapter,
    SqlAlchemyNotificationRepository,
    StubNotificationSender,
)
from zippo_shared import WORKER_SCHEMA
from zippo_shared.clients import CoreHttpClient, InternalServiceError, MobilityHttpClient
from zippo_shared.config import get_settings
from zippo_shared.infrastructure.database import build_engine, build_session_factory, session_scope
from zippo_shared.infrastructure.outbox import PostgresOutboxRelay
from zippo_shared.infrastructure.system_clock import SystemClock, Uuid7Generator

logger = logging.getLogger("zippo.worker")


def _worker_search_path() -> str:
    return get_settings().db_search_path or f"{WORKER_SCHEMA},public"


async def run_dispatch_sweep_once() -> dict[str, int]:
    """Trigger pending vendor-order expiry on core-api and dispatch sweep on mobility-api."""
    settings = get_settings()
    results: dict[str, int] = {}

    if settings.core_service_url:
        core_client = CoreHttpClient(
            base_url=settings.core_service_url,
            service_key=settings.internal_service_key,
            timeout_seconds=settings.internal_http_timeout_seconds,
        )
        try:
            results.update(await core_client.expire_pending_vendor_orders())
        except InternalServiceError as exc:
            logger.warning("worker_core_expire_failed error=%s", exc)

    if settings.mobility_service_url:
        mobility_client = MobilityHttpClient(
            base_url=settings.mobility_service_url,
            service_key=settings.internal_service_key,
            timeout_seconds=settings.internal_http_timeout_seconds,
        )
        try:
            results.update(await mobility_client.run_dispatch_sweep())
        except InternalServiceError as exc:
            logger.warning("worker_mobility_sweep_failed error=%s", exc)

    return results


async def run_outbox_once(*, max_events: int = 25) -> int:
    """Drain due transactional outbox events from worker.outbox_events."""
    settings = get_settings()
    engine = build_engine(
        settings.database_url,
        echo=settings.database_echo,
        search_path=_worker_search_path(),
    )
    factory = build_session_factory(engine)
    published = 0
    try:
        for _ in range(max_events):
            async with session_scope(factory) as session:
                relay = PostgresOutboxRelay(session)
                record = await relay.claim_next_pending()
                if record is None:
                    break
                try:
                    logger.info(
                        "outbox_event_relayed id=%s type=%s source=%s aggregate_id=%s",
                        record.id,
                        record.event_type,
                        record.source_service,
                        record.aggregate_id,
                    )
                    await relay.mark_published(record.id)
                    published += 1
                except Exception as exc:  # pragma: no cover
                    await relay.mark_failed(record.id, str(exc))
    finally:
        await engine.dispose()
    return published


async def run_worker_once() -> int:
    """Process all due queued notification jobs once; returns count processed."""
    settings = get_settings()
    engine = build_engine(
        settings.database_url,
        echo=settings.database_echo,
        search_path=_worker_search_path(),
    )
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


async def run_worker_loop(*, poll_interval_seconds: float | None = None) -> None:
    """Continuous worker loop for notifications, outbox relay, and HTTP sweep scheduling."""
    settings = get_settings()
    interval = poll_interval_seconds or settings.worker_poll_interval_seconds
    sweep_every = max(1, settings.worker_sweep_every_ticks)
    logger.info(
        "Starting ZIPPO worker (core_url=%s, mobility_url=%s)",
        bool(settings.core_service_url),
        bool(settings.mobility_service_url),
    )
    ticks = 0
    while True:
        jobs_count = await run_worker_once()
        outbox_count = await run_outbox_once()
        ticks += 1
        if ticks % sweep_every == 0:
            await run_dispatch_sweep_once()
        if jobs_count == 0 and outbox_count == 0:
            await asyncio.sleep(interval)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_worker_loop())

"""Mobility API microservice entrypoint (`intelligence`, `dispatch`)."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from mobility_api.internal_router import router as internal_router
from mobility_api.modules.dispatch.application.use_cases import DispatchService
from mobility_api.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyDeliveryAssignmentRepository,
    SqlAlchemyDispatchOfferRepository,
    SqlAlchemyRiderDocumentRepository,
    SqlAlchemyRiderLocationRepository,
    SqlAlchemyRiderRepository,
    SqlAlchemyRiderShiftRepository,
    SqlAlchemyServiceZoneRepository,
)
from mobility_api.modules.dispatch.presentation.router import router as dispatch_router
from mobility_api.modules.intelligence.domain.m3_optimizer import RoadFactorTravelTimeAdapter
from mobility_api.modules.intelligence.presentation.router import router as intelligence_router
from zippo_shared import MOBILITY_SCHEMA, MOBILITY_SERVICE_NAME, WORKER_SCHEMA
from zippo_shared.bootstrap.app import create_app
from zippo_shared.clients import CoreHttpClient
from zippo_shared.config import Settings, get_settings
from zippo_shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo_shared.infrastructure.outbox import PostgresOutboxPublisher
from zippo_shared.infrastructure.system_clock import SystemClock, Uuid7Generator

logger = logging.getLogger("zippo.mobility")

MOBILITY_ROUTERS: list[object] = [
    intelligence_router,
    dispatch_router,
]


def create_mobility_app(
    settings: Settings | None = None,
    *,
    core_client: CoreHttpClient | None = None,
) -> FastAPI:
    base_cfg = settings or get_settings()
    cfg = base_cfg.model_copy(
        update={
            "service_mode": "mobility",
            "service_name": base_cfg.service_name
            if base_cfg.service_name != "zippo-api"
            else MOBILITY_SERVICE_NAME,
            "db_search_path": base_cfg.db_search_path
            or f"{MOBILITY_SCHEMA},{WORKER_SCHEMA},public",
        }
    )
    app = create_app(cfg, routers=[*MOBILITY_ROUTERS, internal_router])

    bus = InMemoryEventBus()
    travel_times = RoadFactorTravelTimeAdapter()
    app.state.recent_events = []
    app.state.event_bus = bus
    app.state.travel_times = travel_times

    outbox = PostgresOutboxPublisher(app.state.session_factory, source_service=cfg.service_name)
    app.state.outbox_publisher = outbox

    async def on_event(event) -> None:
        app.state.recent_events.append(event)
        if cfg.database_url.startswith("postgresql"):
            try:
                await outbox.enqueue_event(event)
            except Exception as exc:  # pragma: no cover
                logger.warning("outbox_enqueue_failed event=%s error=%s", event.event_type, exc)

    bus.subscribe_all(on_event)

    client = core_client or CoreHttpClient(
        base_url=cfg.core_service_url or "http://core-api:8001",
        service_key=cfg.internal_service_key,
        timeout_seconds=cfg.internal_http_timeout_seconds,
    )
    app.state.core_client = client

    def build_dispatch(session: AsyncSession) -> DispatchService:
        return DispatchService(
            riders=SqlAlchemyRiderRepository(session),
            rider_docs=SqlAlchemyRiderDocumentRepository(session),
            shifts=SqlAlchemyRiderShiftRepository(session),
            locations=SqlAlchemyRiderLocationRepository(session),
            zones=SqlAlchemyServiceZoneRepository(session),
            offers=SqlAlchemyDispatchOfferRepository(session),
            assignments=SqlAlchemyDeliveryAssignmentRepository(session),
            travel_times=travel_times,
            clock=SystemClock(),
            ids=Uuid7Generator(),
            events=bus,
            offer_timeout_seconds=cfg.rider_offer_timeout_seconds,
            late_slack_threshold_seconds=cfg.late_risk_slack_threshold_seconds,
        )

    app.state.rider_provider_factory = build_dispatch
    app.state.zone_checker_factory = build_dispatch
    return app


app = create_mobility_app()

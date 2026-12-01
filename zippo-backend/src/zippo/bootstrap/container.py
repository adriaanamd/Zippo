"""Modular monolith composition root wiring all bounded contexts and cross-module ports."""

from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from zippo.config import Settings, get_settings
from zippo.modules.admin.router import router as admin_router
from zippo.modules.cash.application.use_cases import CashService
from zippo.modules.cash.infrastructure.repositories import (
    SqlAlchemyBuyerStrikeRepository,
    SqlAlchemyCashRemittanceRepository,
    SqlAlchemyCodCollectionRepository,
    SqlAlchemyLedgerRepository,
    SqlAlchemyRiderCashBalanceRepository,
    SqlAlchemyVendorPayoutRepository,
)
from zippo.modules.cash.presentation.router import router as cash_router
from zippo.modules.catalog.presentation.router import router as catalog_router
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
from zippo.modules.dispatch.presentation.router import router as dispatch_router
from zippo.modules.identity.presentation.router import router as identity_router
from zippo.modules.intelligence.domain.m3_optimizer import RoadFactorTravelTimeAdapter
from zippo.modules.intelligence.presentation.router import router as intelligence_router
from zippo.modules.orders.infrastructure.repositories import SqlAlchemyOrderRepository
from zippo.modules.orders.presentation.router import router as orders_router
from zippo.shared.application.events import DomainEvent
from zippo.shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo.shared.infrastructure.system_clock import SystemClock, Uuid7Generator

ALL_ROUTERS: list[object] = [
    identity_router,
    catalog_router,
    intelligence_router,
    dispatch_router,
    orders_router,
    cash_router,
    admin_router,
]


def wire_modular_monolith(app: FastAPI, settings: Settings | None = None) -> FastAPI:
    """Wire cross-module port adapters and domain event subscribers on the FastAPI app."""
    cfg = settings or app.state.settings
    bus = InMemoryEventBus()
    travel_times = RoadFactorTravelTimeAdapter()

    async def on_domain_event(event: DomainEvent) -> None:
        # Hook for SSE fan-out / audit / metrics projection
        app.state.recent_events.append(event)

    bus.subscribe_all(on_domain_event)
    app.state.recent_events = []
    app.state.event_bus = bus
    app.state.travel_times = travel_times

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

    def build_cash(session: AsyncSession) -> CashService:
        return CashService(
            orders=SqlAlchemyOrderRepository(session),
            riders=SqlAlchemyRiderRepository(session),
            assignments=SqlAlchemyDeliveryAssignmentRepository(session),
            ledger=SqlAlchemyLedgerRepository(session),
            balances=SqlAlchemyRiderCashBalanceRepository(session),
            collections=SqlAlchemyCodCollectionRepository(session),
            remittances=SqlAlchemyCashRemittanceRepository(session),
            payouts=SqlAlchemyVendorPayoutRepository(session),
            strikes=SqlAlchemyBuyerStrikeRepository(session),
            clock=SystemClock(),
            ids=Uuid7Generator(),
            events=bus,
            rider_carry_cap_centavos=cfg.default_rider_cash_cap_centavos,
            new_buyer_cod_cap_centavos=cfg.default_new_buyer_cod_cap_centavos,
            commission_bps=cfg.default_commission_bps,
        )

    def build_ready_dispatcher(session: AsyncSession) -> object:
        from zippo.modules.dispatch.application.coordinator import auto_dispatch_ready_order

        dispatch_svc = build_dispatch(session)

        class _Dispatcher:
            async def dispatch_ready_order(self, order_id: object) -> None:
                from uuid import UUID

                await auto_dispatch_ready_order(session, dispatch_svc, UUID(str(order_id)))

        return _Dispatcher()

    app.state.rider_provider_factory = build_dispatch
    app.state.zone_checker_factory = build_dispatch
    app.state.cod_risk_checker_factory = build_cash
    app.state.strike_recorder_factory = build_cash
    app.state.ready_order_dispatcher_factory = build_ready_dispatcher
    return app


def create_full_app(settings: Settings | None = None) -> FastAPI:
    """Create the complete FastAPI modular monolith with every domain router mounted."""
    from zippo.bootstrap.app import create_app

    cfg = settings or get_settings()
    app = create_app(cfg, routers=ALL_ROUTERS)
    return wire_modular_monolith(app, cfg)

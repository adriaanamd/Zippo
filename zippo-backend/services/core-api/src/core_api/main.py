"""Core API microservice entrypoint (`identity`, `catalog`, `orders`, `cash`, `admin`)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from uuid import UUID

from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core_api.internal_router import router as internal_router
from core_api.mobility_adapter import HttpDeliveryAssignmentRepository, HttpRiderRepository
from core_api.modules.admin.router import router as admin_router
from core_api.modules.cash.application.use_cases import CashService
from core_api.modules.cash.infrastructure.models import RiderCashBalanceORM
from core_api.modules.cash.infrastructure.repositories import (
    SqlAlchemyBuyerStrikeRepository,
    SqlAlchemyCashRemittanceRepository,
    SqlAlchemyCodCollectionRepository,
    SqlAlchemyLedgerRepository,
    SqlAlchemyRiderCashBalanceRepository,
    SqlAlchemyVendorPayoutRepository,
)
from core_api.modules.cash.presentation.router import router as cash_router
from core_api.modules.catalog.infrastructure.models import VendorORM
from core_api.modules.catalog.presentation.router import router as catalog_router
from core_api.modules.identity.presentation.router import router as identity_router
from core_api.modules.orders.domain.state_machine import OrderStatus
from core_api.modules.orders.infrastructure.models import OrderEventORM, OrderORM
from core_api.modules.orders.infrastructure.repositories import SqlAlchemyOrderRepository
from core_api.modules.orders.presentation.router import router as orders_router
from zippo_shared import CORE_SCHEMA, CORE_SERVICE_NAME, WORKER_SCHEMA
from zippo_shared.bootstrap.app import create_app
from zippo_shared.clients import InternalServiceError, MobilityHttpClient
from zippo_shared.config import Settings, get_settings
from zippo_shared.domain.value_objects import uuid7
from zippo_shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo_shared.infrastructure.outbox import PostgresOutboxPublisher
from zippo_shared.infrastructure.system_clock import SystemClock, Uuid7Generator

logger = logging.getLogger("zippo.core")

CORE_ROUTERS: list[object] = [
    identity_router,
    catalog_router,
    orders_router,
    cash_router,
    admin_router,
]


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


async def _escalate_ready_order(session: AsyncSession, order_id: UUID, reason: str) -> None:
    order_row = await session.get(OrderORM, order_id)
    if order_row is None or order_row.status != OrderStatus.READY.value:
        return
    order_row.status = OrderStatus.NEEDS_DISPATCH.value
    session.add(
        OrderEventORM(
            id=uuid7(),
            order_id=order_row.id,
            from_status=OrderStatus.READY.value,
            to_status=OrderStatus.NEEDS_DISPATCH.value,
            actor_id=None,
            reason=reason,
            created_at=datetime.now(UTC),
        )
    )
    await session.flush()


def _build_http_ready_dispatcher(session: AsyncSession, client: MobilityHttpClient) -> object:
    class _HttpDispatcher:
        async def dispatch_ready_order(self, order_id: object) -> None:
            oid = UUID(str(order_id))
            order_row = await session.get(OrderORM, oid)
            if order_row is None:
                return
            vendor_row = await session.get(VendorORM, order_row.vendor_id)
            over_cap = (
                (
                    await session.execute(
                        select(RiderCashBalanceORM.rider_id).where(
                            RiderCashBalanceORM.balance_centavos
                            >= RiderCashBalanceORM.carry_cap_centavos
                        )
                    )
                )
                .scalars()
                .all()
            )
            snapshot = {
                "vendor_lat": vendor_row.lat if vendor_row else 14.835,
                "vendor_lng": vendor_row.lng if vendor_row else 120.283,
                "dropoff_lat": order_row.recipient_lat,
                "dropoff_lng": order_row.recipient_lng,
                "window_start": _utc(order_row.window_start).isoformat(),
                "window_end": _utc(order_row.window_end).isoformat(),
                "prepay_lat": (
                    order_row.prepay_lat if order_row.payer_mode == "buyer_prepay" else None
                ),
                "prepay_lng": (
                    order_row.prepay_lng if order_row.payer_mode == "buyer_prepay" else None
                ),
                "excluded_rider_ids": [str(rid) for rid in over_cap],
            }
            try:
                result = await client.auto_dispatch_order(oid, snapshot=snapshot)
            except InternalServiceError as exc:
                logger.warning("mobility_dispatch_unavailable order_id=%s error=%s", oid, exc)
                await _escalate_ready_order(
                    session,
                    oid,
                    "Mobility service unavailable during auto-dispatch; escalated to ops",
                )
                return
            if result.get("escalated"):
                await _escalate_ready_order(
                    session,
                    oid,
                    "No feasible online rider available; escalated to ops",
                )

    return _HttpDispatcher()


def create_core_app(
    settings: Settings | None = None,
    *,
    mobility_client: MobilityHttpClient | None = None,
) -> FastAPI:
    base_cfg = settings or get_settings()
    cfg = base_cfg.model_copy(
        update={
            "service_mode": "core",
            "service_name": base_cfg.service_name
            if base_cfg.service_name != "zippo-api"
            else CORE_SERVICE_NAME,
            "db_search_path": base_cfg.db_search_path or f"{CORE_SCHEMA},{WORKER_SCHEMA},public",
        }
    )
    app = create_app(cfg, routers=[*CORE_ROUTERS, internal_router])

    bus = InMemoryEventBus()
    app.state.recent_events = []
    app.state.event_bus = bus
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

    client = mobility_client or MobilityHttpClient(
        base_url=cfg.mobility_service_url or "http://mobility-api:8002",
        service_key=cfg.internal_service_key,
        timeout_seconds=cfg.internal_http_timeout_seconds,
    )
    app.state.mobility_client = client

    def build_cash(session: AsyncSession) -> CashService:
        return CashService(
            orders=SqlAlchemyOrderRepository(session),
            riders=HttpRiderRepository(client),
            assignments=HttpDeliveryAssignmentRepository(client),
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

    app.state.cod_risk_checker_factory = build_cash
    app.state.strike_recorder_factory = build_cash
    app.state.ready_order_dispatcher_factory = lambda session: _build_http_ready_dispatcher(
        session, client
    )
    return app


app = create_core_app()

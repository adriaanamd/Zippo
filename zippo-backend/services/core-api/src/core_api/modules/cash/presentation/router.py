"""FastAPI inbound HTTP adapter for rider cash collection/remittance and vendor payouts."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core_api.modules.admin.infrastructure import load_active_config_payload
from core_api.modules.cash.application.use_cases import CashService
from core_api.modules.cash.infrastructure.models import CashRemittanceORM, CodCollectionORM
from core_api.modules.cash.infrastructure.repositories import (
    SqlAlchemyBuyerStrikeRepository,
    SqlAlchemyCashRemittanceRepository,
    SqlAlchemyCodCollectionRepository,
    SqlAlchemyLedgerRepository,
    SqlAlchemyRiderCashBalanceRepository,
    SqlAlchemyVendorPayoutRepository,
)
from core_api.modules.catalog.infrastructure.repositories import SqlAlchemyVendorRepository
from core_api.mobility_adapter import (
    HttpDeliveryAssignmentRepository,
    HttpRiderRepository,
    get_mobility_client,
)
from zippo_shared.domain.enums import UserRole
from zippo_shared.auth import (
    AuthPrincipal,
    get_db_session,
    get_event_bus,
    require_roles,
)
from core_api.modules.orders.domain.state_machine import OrderStatus
from core_api.modules.orders.infrastructure.models import OrderORM
from core_api.modules.orders.infrastructure.repositories import SqlAlchemyOrderRepository
from zippo_shared.domain.exceptions import ForbiddenError
from zippo_shared.infrastructure.system_clock import SystemClock, Uuid7Generator

router = APIRouter(prefix="/v1", tags=["cash"])


async def get_cash_service(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> CashService:
    settings = request.app.state.settings
    _, config = await load_active_config_payload(session)
    commission_pct = float(config.get("commission_pct", settings.default_commission_bps / 100))
    mobility_client = get_mobility_client(request)
    return CashService(
        orders=SqlAlchemyOrderRepository(session),
        riders=HttpRiderRepository(mobility_client),
        assignments=HttpDeliveryAssignmentRepository(mobility_client),
        ledger=SqlAlchemyLedgerRepository(session),
        balances=SqlAlchemyRiderCashBalanceRepository(session),
        collections=SqlAlchemyCodCollectionRepository(session),
        remittances=SqlAlchemyCashRemittanceRepository(session),
        payouts=SqlAlchemyVendorPayoutRepository(session),
        strikes=SqlAlchemyBuyerStrikeRepository(session),
        clock=SystemClock(),
        ids=Uuid7Generator(),
        events=get_event_bus(request),
        rider_carry_cap_centavos=int(
            config.get("rider_cash_cap_centavos", settings.default_rider_cash_cap_centavos)
        ),
        new_buyer_cod_cap_centavos=int(
            config.get("cod_cap_centavos", settings.default_new_buyer_cod_cap_centavos)
        ),
        cod_strike_block_after=int(config.get("cod_strike_block_after", 3)),
        commission_bps=round(commission_pct * 100),
    )


class CollectCashResponse(BaseModel):
    order_id: UUID
    collected_centavos: int
    fee_waived: bool
    rider_balance_centavos: int
    exceeds_carry_cap: bool


class RemittanceRequest(BaseModel):
    remitted_centavos: int = Field(ge=0)


class RemittanceResponse(BaseModel):
    id: UUID
    expected_centavos: int
    remitted_centavos: int
    variance_centavos: int
    status: str


class PayoutResponse(BaseModel):
    id: UUID
    period_label: str
    gross_centavos: int
    commission_centavos: int
    net_centavos: int
    status: str
    transfer_reference: str = ""
    paid_at: datetime | None = None
    created_at: datetime


@router.post("/rider/jobs/{order_id}/collect-cash", response_model=CollectCashResponse)
async def collect_cash(
    order_id: UUID,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: CashService = Depends(get_cash_service),
) -> CollectCashResponse:
    col, bal = await service.record_cod_collection(
        rider_user_id=principal.user_id,
        order_id=order_id,
    )
    return CollectCashResponse(
        order_id=col.order_id,
        collected_centavos=col.amount.centavos,
        fee_waived=col.fee_waived,
        rider_balance_centavos=bal.balance.centavos,
        exceeds_carry_cap=bal.exceeds_carry_cap,
    )


@router.post("/rider/remittances", response_model=RemittanceResponse, status_code=201)
async def submit_remittance(
    payload: RemittanceRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: CashService = Depends(get_cash_service),
) -> RemittanceResponse:
    rem = await service.submit_remittance(
        rider_user_id=principal.user_id,
        remitted_centavos=payload.remitted_centavos,
    )
    return RemittanceResponse(
        id=rem.id,
        expected_centavos=rem.expected.centavos,
        remitted_centavos=rem.remitted.centavos,
        variance_centavos=rem.variance.centavos,
        status=rem.status,
    )


@router.get("/rider/cash")
async def get_rider_cash_balance(
    request: Request,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: CashService = Depends(get_cash_service),
) -> dict[str, object]:
    rider = await HttpRiderRepository(get_mobility_client(request)).get_by_user(principal.user_id)
    if rider is None:
        raise ForbiddenError("No rider profile")
    bal = await service._balances.get_or_create(rider.id, carry_cap_centavos=service._carry_cap)
    return {
        "balance_centavos": bal.balance.centavos,
        "carry_cap_centavos": bal.carry_cap.centavos,
        "exceeds_carry_cap": bal.exceeds_carry_cap,
    }


@router.get("/rider/cash/details")
async def get_rider_cash_details(
    request: Request,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    session: AsyncSession = Depends(get_db_session),
    service: CashService = Depends(get_cash_service),
) -> dict[str, object]:
    rider = await HttpRiderRepository(get_mobility_client(request)).get_by_user(principal.user_id)
    if rider is None:
        raise ForbiddenError("No rider profile")
    bal = await service._balances.get_or_create(rider.id, carry_cap_centavos=service._carry_cap)
    col_rows = (
        (
            await session.execute(
                select(CodCollectionORM)
                .where(CodCollectionORM.rider_id == rider.id)
                .order_by(CodCollectionORM.collected_at.desc())
            )
        )
        .scalars()
        .all()
    )
    order_ids = [c.order_id for c in col_rows]
    orders_map = (
        {
            o.id: o
            for o in (
                await session.execute(select(OrderORM).where(OrderORM.id.in_(order_ids)))
            )
            .scalars()
            .all()
        }
        if order_ids
        else {}
    )
    rem_rows = (
        (
            await session.execute(
                select(CashRemittanceORM)
                .where(CashRemittanceORM.rider_id == rider.id)
                .order_by(CashRemittanceORM.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    today_utc = datetime.now(UTC).date()
    earnings_total_c = 0
    earnings_today_c = 0
    for c in col_rows:
        if c.fee_waived:
            continue
        o = orders_map.get(c.order_id)
        if o is None:
            continue
        fee_c = o.delivery_fee_centavos + o.prepay_fee_centavos
        earnings_total_c += fee_c
        if c.collected_at.date() == today_utc:
            earnings_today_c += fee_c

    return {
        "balance_centavos": bal.balance.centavos,
        "carry_cap_centavos": bal.carry_cap.centavos,
        "exceeds_carry_cap": bal.exceeds_carry_cap,
        "earnings_total_centavos": earnings_total_c,
        "earnings_today_centavos": earnings_today_c,
        "net_remittance_centavos": max(0, bal.balance.centavos - earnings_total_c),
        "surplus_payout_centavos": max(0, earnings_total_c - bal.balance.centavos),
        "collections": [
            {
                "id": str(c.id),
                "order_id": str(c.order_id),
                "order_code": orders_map[c.order_id].order_code
                if c.order_id in orders_map
                else str(c.order_id)[:8],
                "payer_mode": orders_map[c.order_id].payer_mode
                if c.order_id in orders_map
                else "buyer_dropoff",
                "amount_centavos": c.amount_centavos,
                "fee_waived": c.fee_waived,
                "status": orders_map[c.order_id].status
                if c.order_id in orders_map
                else "cash_collected",
                "collected_at": c.collected_at.isoformat(),
            }
            for c in col_rows
        ],
        "remittances": [
            {
                "id": str(r.id),
                "expected_centavos": r.expected_centavos,
                "remitted_centavos": r.remitted_centavos,
                "variance_centavos": r.variance_centavos,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in rem_rows
        ],
    }


@router.get("/vendor/payouts", response_model=list[PayoutResponse])
async def list_vendor_payouts(
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER)),
    session: AsyncSession = Depends(get_db_session),
    service: CashService = Depends(get_cash_service),
) -> list[PayoutResponse]:
    vendor = await SqlAlchemyVendorRepository(session).get_by_owner(principal.user_id)
    if vendor is None:
        return []
    payouts = await service._payouts.list_by_vendor(vendor.id)
    return [
        PayoutResponse(
            id=p.id,
            period_label=p.period_label,
            gross_centavos=p.gross.centavos,
            commission_centavos=p.commission.centavos,
            net_centavos=p.net.centavos,
            status=p.status,
            transfer_reference=p.transfer_reference,
            paid_at=p.paid_at,
            created_at=p.created_at,
        )
        for p in payouts
    ]


@router.get("/vendor/payouts/summary")
async def get_vendor_payout_summary(
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    session: AsyncSession = Depends(get_db_session),
    service: CashService = Depends(get_cash_service),
) -> dict[str, object]:
    vendor = await SqlAlchemyVendorRepository(session).get_by_owner(principal.user_id)
    if vendor is None:
        return {
            "eligible_centavos": 0,
            "pending_remittance_centavos": 0,
            "commission_centavos": 0,
            "commission_bps": service._commission_bps,
            "total_orders": 0,
            "daily_totals_centavos": [0, 0, 0, 0, 0, 0, 0],
            "payouts": [],
            "per_order_breakdown": [],
        }
    orders = await service._orders.list_by_vendor(vendor.id)
    eligible_orders = [
        o for o in orders if o.status == OrderStatus.CASH_REMITTED and o.payout_id is None
    ]
    pending_orders = [
        o
        for o in orders
        if o.status in {OrderStatus.PICKED_UP, OrderStatus.DELIVERED, OrderStatus.CASH_COLLECTED}
    ]
    gross_c = sum(o.subtotal.centavos for o in eligible_orders)
    commission_c = (gross_c * service._commission_bps) // 10_000
    eligible_net_c = gross_c - commission_c
    pending_c = sum(o.subtotal.centavos for o in pending_orders)

    # 7-day breakdown by weekday index (Mon=0 .. Sun=6)
    daily = [0] * 7
    for o in orders:
        if o.status != OrderStatus.CANCELLED and o.created_at is not None:
            daily[o.created_at.weekday()] += o.subtotal.centavos

    per_order = []
    for o in orders:
        if o.status == OrderStatus.CANCELLED:
            continue
        o_gross = o.subtotal.centavos
        o_comm = (o_gross * service._commission_bps) // 10_000
        o_net = o_gross - o_comm
        if o.payout_id is not None:
            settlement_state = "settled"
        elif o.status == OrderStatus.CASH_REMITTED:
            settlement_state = "eligible"
        elif o.status == OrderStatus.CASH_COLLECTED:
            settlement_state = "awaiting_remittance"
        else:
            settlement_state = "in_transit"
        per_order.append(
            {
                "order_id": str(o.id),
                "order_code": o.order_code,
                "status": o.status.value,
                "gross_centavos": o_gross,
                "commission_centavos": o_comm,
                "net_centavos": o_net,
                "payout_id": str(o.payout_id) if o.payout_id else None,
                "settlement_state": settlement_state,
                "created_at": o.created_at.isoformat() if o.created_at else "",
            }
        )

    payouts = await service._payouts.list_by_vendor(vendor.id)
    return {
        "eligible_centavos": eligible_net_c,
        "pending_remittance_centavos": pending_c,
        "commission_centavos": commission_c,
        "commission_bps": service._commission_bps,
        "total_orders": len(orders),
        "daily_totals_centavos": daily,
        "payouts": [
            {
                "id": str(p.id),
                "period_label": p.period_label,
                "gross_centavos": p.gross.centavos,
                "commission_centavos": p.commission.centavos,
                "net_centavos": p.net.centavos,
                "status": p.status,
                "transfer_reference": p.transfer_reference,
                "paid_at": p.paid_at.isoformat() if p.paid_at else None,
                "created_at": p.created_at.isoformat(),
            }
            for p in payouts
        ],
        "per_order_breakdown": per_order,
    }

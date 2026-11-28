"""FastAPI inbound HTTP adapter for rider cash collection/remittance and vendor payouts."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from zippo.modules.cash.application.use_cases import CashService
from zippo.modules.cash.infrastructure.repositories import (
    SqlAlchemyBuyerStrikeRepository,
    SqlAlchemyCashRemittanceRepository,
    SqlAlchemyCodCollectionRepository,
    SqlAlchemyLedgerRepository,
    SqlAlchemyRiderCashBalanceRepository,
    SqlAlchemyVendorPayoutRepository,
)
from zippo.modules.catalog.infrastructure.repositories import SqlAlchemyVendorRepository
from zippo.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyDeliveryAssignmentRepository,
    SqlAlchemyRiderRepository,
)
from zippo.modules.identity.domain.models import UserRole
from zippo.modules.identity.presentation.dependencies import (
    AuthPrincipal,
    get_db_session,
    get_event_bus,
    require_roles,
)
from zippo.modules.orders.infrastructure.repositories import SqlAlchemyOrderRepository
from zippo.shared.domain.exceptions import ForbiddenError
from zippo.shared.infrastructure.system_clock import SystemClock, Uuid7Generator

router = APIRouter(prefix="/v1", tags=["cash"])


def get_cash_service(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> CashService:
    settings = request.app.state.settings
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
        events=get_event_bus(request),
        rider_carry_cap_centavos=settings.default_rider_cash_cap_centavos,
        new_buyer_cod_cap_centavos=settings.default_new_buyer_cod_cap_centavos,
        commission_bps=settings.default_commission_bps,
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
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    session: AsyncSession = Depends(get_db_session),
    service: CashService = Depends(get_cash_service),
) -> dict[str, object]:
    rider = await SqlAlchemyRiderRepository(session).get_by_user(principal.user_id)
    if rider is None:
        raise ForbiddenError("No rider profile")
    bal = await service._balances.get_or_create(rider.id, carry_cap_centavos=service._carry_cap)
    return {
        "balance_centavos": bal.balance.centavos,
        "carry_cap_centavos": bal.carry_cap.centavos,
        "exceeds_carry_cap": bal.exceeds_carry_cap,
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
            created_at=p.created_at,
        )
        for p in payouts
    ]

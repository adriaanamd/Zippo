"""FastAPI inbound HTTP & SSE adapters for buyer, vendor, and rider order workflows."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from zippo.modules.catalog.infrastructure.repositories import (
    SqlAlchemyProductRepository,
    SqlAlchemyVendorRepository,
)
from zippo.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyDeliveryAssignmentRepository,
    SqlAlchemyRiderLocationRepository,
    SqlAlchemyRiderRepository,
)
from zippo.modules.identity.domain.models import UserRole
from zippo.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from zippo.modules.identity.presentation.dependencies import (
    AuthPrincipal,
    get_current_principal,
    get_db_session,
    get_event_bus,
    require_roles,
)
from zippo.modules.orders.application.use_cases import (
    CodRiskChecker,
    DefaultCodRiskChecker,
    OrderService,
)
from zippo.modules.orders.domain.models import Order, PayerMode
from zippo.modules.orders.domain.state_machine import OrderStatus
from zippo.modules.orders.infrastructure.repositories import (
    SqlAlchemyDeliveryProofRepository,
    SqlAlchemyOrderRepository,
)
from zippo.shared.infrastructure.system_clock import SystemClock, Uuid7Generator

router = APIRouter(prefix="/v1", tags=["orders"])


def get_order_service(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> OrderService:
    settings = request.app.state.settings
    risk_checker: CodRiskChecker = getattr(
        request.app.state,
        "cod_risk_checker_factory",
        lambda _s: DefaultCodRiskChecker(settings.default_new_buyer_cod_cap_centavos),
    )(session)
    return OrderService(
        orders=SqlAlchemyOrderRepository(session),
        proofs=SqlAlchemyDeliveryProofRepository(session),
        users=SqlAlchemyUserRepository(session),
        vendors=SqlAlchemyVendorRepository(session),
        products=SqlAlchemyProductRepository(session),
        riders=SqlAlchemyRiderRepository(session),
        assignments=SqlAlchemyDeliveryAssignmentRepository(session),
        cod_risk=risk_checker,
        clock=SystemClock(),
        ids=Uuid7Generator(),
        events=get_event_bus(request),
        service_fee_centavos=settings.default_service_fee_centavos,
        prepay_fee_centavos=settings.default_prepay_stop_fee_centavos,
    )


class CreateOrderRequest(BaseModel):
    product_id: UUID
    quantity: int = Field(default=1, gt=0)
    payer_mode: PayerMode
    delivery_fee_centavos: int = Field(default=6000, ge=0)
    window_start: datetime
    window_end: datetime
    recipient_name: str
    recipient_address: str
    recipient_lat: float
    recipient_lng: float
    delivery_notes: str = ""
    is_surprise: bool = False
    hide_sender_name: bool = False
    gift_message: str = Field(default="", max_length=300)
    budget_max_centavos: int | None = None
    recipient_accepted_cod: bool = False


class OrderEventDTO(BaseModel):
    from_status: str | None
    to_status: str
    reason: str
    created_at: datetime


class OrderResponse(BaseModel):
    id: UUID
    order_code: str
    status: OrderStatus
    payer_mode: PayerMode
    subtotal_centavos: int
    delivery_fee_centavos: int
    service_fee_centavos: int
    prepay_fee_centavos: int
    total_centavos: int
    total_php: float
    window_start: datetime
    window_end: datetime
    recipient_name: str
    is_surprise: bool
    events: list[OrderEventDTO]


class VendorOrderStatusRequest(BaseModel):
    status: OrderStatus
    reason: str = ""


class DeliverOrderRequest(BaseModel):
    photo_url: str
    recipient_code: str | None = None


def _to_order_resp(order: Order) -> OrderResponse:
    return OrderResponse(
        id=order.id,
        order_code=order.order_code,
        status=order.status,
        payer_mode=order.payer_mode,
        subtotal_centavos=order.subtotal.centavos,
        delivery_fee_centavos=order.delivery_fee.centavos,
        service_fee_centavos=order.service_fee.centavos,
        prepay_fee_centavos=order.prepay_fee.centavos,
        total_centavos=order.total.centavos,
        total_php=order.total.pesos,
        window_start=order.window.start,
        window_end=order.window.end,
        recipient_name=order.recipient_name,
        is_surprise=order.is_surprise,
        events=[
            OrderEventDTO(
                from_status=e.from_status.value if e.from_status else None,
                to_status=e.to_status.value,
                reason=e.reason,
                created_at=e.created_at,
            )
            for e in order.events
        ],
    )


@router.post("/orders", response_model=OrderResponse, status_code=201)
async def create_cod_order(
    payload: CreateOrderRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    principal: AuthPrincipal = Depends(get_current_principal),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order = await service.place_cod_order(
        buyer_id=principal.user_id,
        idempotency_key=idempotency_key,
        product_id=payload.product_id,
        quantity=payload.quantity,
        payer_mode=payload.payer_mode,
        delivery_fee_centavos=payload.delivery_fee_centavos,
        window_start=payload.window_start,
        window_end=payload.window_end,
        recipient_name=payload.recipient_name,
        recipient_address=payload.recipient_address,
        recipient_lat=payload.recipient_lat,
        recipient_lng=payload.recipient_lng,
        delivery_notes=payload.delivery_notes,
        is_surprise=payload.is_surprise,
        hide_sender_name=payload.hide_sender_name,
        gift_message=payload.gift_message,
        budget_max_centavos=payload.budget_max_centavos,
        recipient_accepted_cod=payload.recipient_accepted_cod,
    )
    return _to_order_resp(order)


@router.get("/orders", response_model=list[OrderResponse])
async def list_my_orders(
    principal: AuthPrincipal = Depends(get_current_principal),
    service: OrderService = Depends(get_order_service),
) -> list[OrderResponse]:
    orders = await service._orders.list_by_buyer(principal.user_id)
    return [_to_order_resp(o) for o in orders]


@router.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    principal: AuthPrincipal = Depends(get_current_principal),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order = await service.get_order_for_buyer(buyer_id=principal.user_id, order_id=order_id)
    return _to_order_resp(order)


@router.get("/orders/{order_id}/track")
async def track_order_sse(
    order_id: UUID,
    principal: AuthPrincipal = Depends(get_current_principal),
    session: AsyncSession = Depends(get_db_session),
    service: OrderService = Depends(get_order_service),
) -> StreamingResponse:
    """SSE tracking stream; exposes live rider location ONLY after pickup (PRD FR-DEL-02)."""
    order = await service.get_order_for_buyer(buyer_id=principal.user_id, order_id=order_id)
    rider_loc: dict[str, float] | None = None
    if order.status == OrderStatus.PICKED_UP:
        assignment = await SqlAlchemyDeliveryAssignmentRepository(session).get_active_for_order(
            order.id
        )
        if assignment is not None:
            ping = await SqlAlchemyRiderLocationRepository(session).get_latest(assignment.rider_id)
            if ping is not None:
                rider_loc = {"lat": ping.point.lat, "lng": ping.point.lng}

    snapshot = {
        "order_id": str(order.id),
        "order_code": order.order_code,
        "status": order.status.value,
        "rider_location": rider_loc,
    }

    async def event_stream() -> AsyncIterator[str]:
        yield f"event: order_status\ndata: {json.dumps(snapshot)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/vendor/orders", response_model=list[OrderResponse])
async def list_vendor_orders(
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    session: AsyncSession = Depends(get_db_session),
) -> list[OrderResponse]:
    vendor = await SqlAlchemyVendorRepository(session).get_by_owner(principal.user_id)
    if vendor is None:
        return []
    orders = await SqlAlchemyOrderRepository(session).list_by_vendor(vendor.id)
    return [_to_order_resp(o) for o in orders]


@router.patch("/vendor/orders/{order_id}", response_model=OrderResponse)
async def update_vendor_order_status(
    order_id: UUID,
    payload: VendorOrderStatusRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order = await service.vendor_transition(
        owner_user_id=principal.user_id,
        order_id=order_id,
        target_status=payload.status,
        reason=payload.reason,
    )
    return _to_order_resp(order)


@router.post("/rider/jobs/{order_id}/pickup", response_model=OrderResponse)
async def rider_pickup_order(
    order_id: UUID,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order = await service.rider_pickup(rider_user_id=principal.user_id, order_id=order_id)
    return _to_order_resp(order)


@router.post("/rider/jobs/{order_id}/deliver", response_model=OrderResponse)
async def rider_deliver_order(
    order_id: UUID,
    payload: DeliverOrderRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order, _ = await service.rider_deliver(
        rider_user_id=principal.user_id,
        order_id=order_id,
        photo_url=payload.photo_url,
        recipient_code=payload.recipient_code,
    )
    return _to_order_resp(order)

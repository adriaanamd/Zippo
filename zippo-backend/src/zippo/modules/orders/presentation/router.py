"""FastAPI inbound HTTP & SSE adapters for buyer, vendor, and rider order workflows."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, File, Header, Request, UploadFile
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from zippo.modules.admin.infrastructure import load_active_config_payload
from zippo.modules.cash.infrastructure.models import CodCollectionORM
from zippo.modules.cash.presentation.router import get_cash_service
from zippo.modules.catalog.infrastructure.models import ProductORM, VendorORM
from zippo.modules.catalog.infrastructure.repositories import (
    SqlAlchemyProductRepository,
    SqlAlchemyVendorRepository,
)
from zippo.modules.dispatch.application.fees import calculate_delivery_fee_centavos
from zippo.modules.dispatch.infrastructure.models import (
    DeliveryAssignmentORM,
    RiderLocationORM,
    RiderORM,
)
from zippo.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyDeliveryAssignmentRepository,
    SqlAlchemyRiderLocationRepository,
    SqlAlchemyRiderRepository,
    SqlAlchemyServiceZoneRepository,
)
from zippo.modules.identity.domain.models import UserRole
from zippo.modules.identity.infrastructure.models import UserORM
from zippo.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from zippo.modules.identity.presentation.dependencies import (
    AuthPrincipal,
    get_current_principal,
    get_db_session,
    get_event_bus,
    require_roles,
)
from zippo.modules.intelligence.infrastructure.repositories import GiftRequestORM
from zippo.modules.notifications.application import NotificationService
from zippo.modules.notifications.domain import NotificationChannel
from zippo.modules.notifications.infrastructure import (
    NotificationORM,
    PostgresJobQueueAdapter,
    SqlAlchemyNotificationRepository,
    StubNotificationSender,
)
from zippo.modules.orders.application.use_cases import (
    OrderService,
    ReadyOrderDispatcher,
)
from zippo.modules.orders.domain.models import Order, PayerMode
from zippo.modules.orders.domain.state_machine import OrderStatus
from zippo.modules.orders.infrastructure.models import DeliveryProofORM
from zippo.modules.orders.infrastructure.repositories import (
    SqlAlchemyDeliveryProofRepository,
    SqlAlchemyOrderRepository,
)
from zippo.shared.domain.exceptions import ForbiddenError, NotFoundError, ValidationError
from zippo.shared.domain.value_objects import GeoPoint
from zippo.shared.infrastructure.system_clock import SystemClock, Uuid7Generator
from zippo.shared.infrastructure.uploads import (
    PROOF_IMAGE_TYPES,
    read_uploaded_file,
    save_uploaded_file,
)

router = APIRouter(prefix="/v1", tags=["orders"])


class _SqlAlchemyPrepayLookup:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def has_collected_cash(self, order_id: UUID) -> bool:
        row = (
            await self._session.execute(
                select(CodCollectionORM.id).where(CodCollectionORM.order_id == order_id)
            )
        ).scalar_one_or_none()
        return row is not None


class _NotificationVendorAlerts:
    def __init__(self, session: AsyncSession, sender: StubNotificationSender) -> None:
        self._repo = SqlAlchemyNotificationRepository(session)
        self._svc = NotificationService(
            repo=self._repo,
            sender=sender,
            jobs=PostgresJobQueueAdapter(session),
            clock=SystemClock(),
            ids=Uuid7Generator(),
        )

    async def send_new_order_alert(self, *, vendor_owner_id: UUID, order_id: UUID) -> None:
        if await self._repo.is_opted_out(user_id=vendor_owner_id, purpose="vendor_new_order"):
            return
        await self._svc.send_vendor_order_alert_with_escalation(
            vendor_owner_id=vendor_owner_id,
            order_id=order_id,
        )

    async def send_delay_alert(
        self,
        *,
        buyer_id: UUID,
        order_id: UUID,
        order_code: str,
        delay_minutes: int,
        reason: str,
        late_risk: bool,
    ) -> None:
        await self._svc.send_transactional(
            user_id=buyer_id,
            channel=NotificationChannel.PUSH,
            template="order.vendor_delayed",
            payload={
                "order_id": str(order_id),
                "order_code": order_code,
                "delay_minutes": delay_minutes,
                "reason": reason,
                "late_risk": late_risk,
            },
        )


async def get_order_service(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> OrderService:
    settings = request.app.state.settings
    _, config = await load_active_config_payload(session)
    cash_service = await get_cash_service(request, session)
    dispatcher_factory = getattr(request.app.state, "ready_order_dispatcher_factory", None)
    ready_dispatcher: ReadyOrderDispatcher | None = (
        dispatcher_factory(session) if dispatcher_factory is not None else None
    )
    sender = getattr(request.app.state, "notification_sender", None) or StubNotificationSender()
    return OrderService(
        orders=SqlAlchemyOrderRepository(session),
        proofs=SqlAlchemyDeliveryProofRepository(session),
        users=SqlAlchemyUserRepository(session),
        vendors=SqlAlchemyVendorRepository(session),
        products=SqlAlchemyProductRepository(session),
        riders=SqlAlchemyRiderRepository(session),
        assignments=SqlAlchemyDeliveryAssignmentRepository(session),
        cod_risk=cash_service,
        strike_recorder=cash_service,
        prepay_lookup=_SqlAlchemyPrepayLookup(session),
        ready_dispatcher=ready_dispatcher,
        vendor_alerts=_NotificationVendorAlerts(session, sender),
        clock=SystemClock(),
        ids=Uuid7Generator(),
        events=get_event_bus(request),
        service_fee_centavos=int(
            config.get("service_fee_centavos", settings.default_service_fee_centavos)
        ),
        prepay_fee_centavos=settings.default_prepay_stop_fee_centavos,
        vendor_accept_timeout_seconds=settings.vendor_accept_timeout_seconds,
    )


class CreateOrderRequest(BaseModel):
    product_id: UUID
    gift_request_id: UUID | None = None
    quantity: int = Field(default=1, gt=0)
    payer_mode: PayerMode
    delivery_fee_centavos: int = Field(default=6000, ge=0)
    window_start: datetime
    window_end: datetime
    recipient_name: str
    recipient_address: str
    recipient_lat: float
    recipient_lng: float
    prepay_address: str = ""
    prepay_lat: float | None = None
    prepay_lng: float | None = None
    delivery_notes: str = ""
    is_surprise: bool = False
    hide_sender_name: bool = False
    gift_message: str = Field(default="", max_length=300)
    expected_recipient_code: str | None = Field(default=None, min_length=4, max_length=4)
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
    product_name: str = ""
    vendor_name: str = ""
    vendor_area: str = ""
    vendor_lat: float | None = None
    vendor_lng: float | None = None
    recipient_address: str = ""
    recipient_lat: float | None = None
    recipient_lng: float | None = None
    prepay_address: str = ""
    prepay_lat: float | None = None
    prepay_lng: float | None = None
    gift_message: str = ""
    hide_sender_name: bool = False
    delivery_notes: str = ""
    buyer_name: str = ""
    assigned_rider_name: str | None = None
    rider_lat: float | None = None
    rider_lng: float | None = None
    recipient_pin: str | None = None
    proof_photo_url: str | None = None
    vendor_accept_deadline: datetime | None = None
    vendor_delay_minutes: int = 0
    vendor_delay_reason: str = ""
    events: list[OrderEventDTO]


class VendorOrderStatusRequest(BaseModel):
    status: OrderStatus
    reason: str = ""


class VendorDelayRequest(BaseModel):
    delay_minutes: int = Field(gt=0, le=180)
    reason: str = Field(min_length=2, max_length=255)


class DeliverOrderRequest(BaseModel):
    photo_url: str
    recipient_code: str | None = None


class DeliveryIssueRequest(BaseModel):
    outcome: str = "failed_delivery"  # failed_delivery | refused_at_door
    reason: str
    contact_attempts: int = Field(default=1, ge=0, le=20)
    waited_minutes: int = Field(default=5, ge=0, le=120)
    return_to_vendor: bool = False
    no_cash_available: bool = False


def _to_order_resp(
    order: Order,
    *,
    product_name: str = "",
    vendor_name: str = "",
    vendor_area: str = "",
    vendor_lat: float | None = None,
    vendor_lng: float | None = None,
    buyer_name: str = "",
    assigned_rider_name: str | None = None,
    rider_lat: float | None = None,
    rider_lng: float | None = None,
    recipient_pin: str | None = None,
    proof_photo_url: str | None = None,
    mask_recipient_privacy: bool = False,
) -> OrderResponse:
    visible_addr = (
        order.visible_address_for_role(is_assigned_active_rider=False, is_admin=False)
        if mask_recipient_privacy
        else order.recipient_address
    )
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
        product_name=product_name,
        vendor_name=vendor_name,
        vendor_area=vendor_area,
        vendor_lat=vendor_lat,
        vendor_lng=vendor_lng,
        recipient_address=visible_addr,
        recipient_lat=None if mask_recipient_privacy else order.recipient_point.lat,
        recipient_lng=None if mask_recipient_privacy else order.recipient_point.lng,
        prepay_address="" if mask_recipient_privacy else order.prepay_address,
        prepay_lat=None
        if mask_recipient_privacy
        else (order.prepay_point.lat if order.prepay_point else None),
        prepay_lng=None
        if mask_recipient_privacy
        else (order.prepay_point.lng if order.prepay_point else None),
        gift_message=order.gift_message,
        hide_sender_name=order.hide_sender_name,
        delivery_notes=order.delivery_notes,
        buyer_name=buyer_name,
        assigned_rider_name=assigned_rider_name,
        rider_lat=rider_lat,
        rider_lng=rider_lng,
        recipient_pin=recipient_pin,
        proof_photo_url=proof_photo_url,
        vendor_accept_deadline=order.vendor_accept_deadline,
        vendor_delay_minutes=order.vendor_delay_minutes,
        vendor_delay_reason=order.vendor_delay_reason,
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


async def _enrich_orders(
    orders: list[Order],
    session: AsyncSession,
    *,
    include_rider_tracking: bool = False,
    include_buyer_pin: bool = False,
    mask_recipient_privacy: bool = False,
) -> list[OrderResponse]:
    if not orders:
        return []
    order_ids = {o.id for o in orders}
    product_ids = {o.product_id for o in orders}
    vendor_ids = {o.vendor_id for o in orders}
    buyer_ids = {o.buyer_id for o in orders}
    prods = {
        p.id: p
        for p in (await session.execute(select(ProductORM).where(ProductORM.id.in_(product_ids))))
        .scalars()
        .all()
    }
    vendors = {
        v.id: v
        for v in (await session.execute(select(VendorORM).where(VendorORM.id.in_(vendor_ids))))
        .scalars()
        .all()
    }
    buyers = {
        u.id: u
        for u in (await session.execute(select(UserORM).where(UserORM.id.in_(buyer_ids))))
        .scalars()
        .all()
    }
    proofs_by_order = {
        pr.order_id: pr.photo_url
        for pr in (
            await session.execute(
                select(DeliveryProofORM).where(DeliveryProofORM.order_id.in_(order_ids))
            )
        )
        .scalars()
        .all()
    }
    order_rider: dict[UUID, tuple[str, float | None, float | None]] = {}
    if include_rider_tracking:
        assignments = (
            (
                await session.execute(
                    select(DeliveryAssignmentORM).where(
                        DeliveryAssignmentORM.order_id.in_(order_ids),
                        DeliveryAssignmentORM.status == "active",
                    )
                )
            )
            .scalars()
            .all()
        )
        rider_ids = {a.rider_id for a in assignments}
        if rider_ids:
            riders_by_id = {
                r.id: r
                for r in (
                    await session.execute(select(RiderORM).where(RiderORM.id.in_(rider_ids)))
                )
                .scalars()
                .all()
            }
            rider_locs: dict[UUID, tuple[float, float]] = {}
            for rid in rider_ids:
                ping = (
                    await session.execute(
                        select(RiderLocationORM)
                        .where(RiderLocationORM.rider_id == rid)
                        .order_by(RiderLocationORM.recorded_at.desc())
                        .limit(1)
                    )
                ).scalar_one_or_none()
                if ping is not None:
                    rider_locs[rid] = (ping.lat, ping.lng)
            for a in assignments:
                r = riders_by_id.get(a.rider_id)
                loc = rider_locs.get(a.rider_id)
                order_rider[a.order_id] = (
                    r.full_name if r else "Assigned rider",
                    loc[0] if loc else None,
                    loc[1] if loc else None,
                )

    out: list[OrderResponse] = []
    for o in orders:
        p = prods.get(o.product_id)
        v = vendors.get(o.vendor_id)
        b = buyers.get(o.buyer_id)
        rider_info = order_rider.get(o.id)
        out.append(
            _to_order_resp(
                o,
                product_name=p.name if p else "",
                vendor_name=v.shop_name if v else "",
                vendor_area=v.area if v else "",
                vendor_lat=v.lat if v else None,
                vendor_lng=v.lng if v else None,
                buyer_name=b.full_name if b else "",
                assigned_rider_name=rider_info[0] if rider_info else None,
                rider_lat=rider_info[1] if rider_info else None,
                rider_lng=rider_info[2] if rider_info else None,
                recipient_pin=(
                    o.expected_recipient_code
                    if include_buyer_pin and not o.is_surprise
                    else None
                ),
                proof_photo_url=proofs_by_order.get(o.id),
                mask_recipient_privacy=mask_recipient_privacy,
            )
        )
    return out


@router.post("/orders", response_model=OrderResponse, status_code=201)
async def create_cod_order(
    payload: CreateOrderRequest,
    request: Request,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    principal: AuthPrincipal = Depends(get_current_principal),
    session: AsyncSession = Depends(get_db_session),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    existing_order = await service._orders.get_by_idempotency_key(idempotency_key)
    if existing_order is not None:
        return (await _enrich_orders([existing_order], session, include_buyer_pin=True))[0]
    if payload.gift_request_id is not None:
        gift_request = await session.get(GiftRequestORM, payload.gift_request_id)
        if gift_request is None:
            raise NotFoundError("Recommendation session not found")
        if gift_request.buyer_id is not None and gift_request.buyer_id != principal.user_id:
            raise ForbiddenError("Recommendation session belongs to another buyer")
    _, runtime_config = await load_active_config_payload(session)
    fee_rules = runtime_config.get("delivery_fee_rules", {})
    if not isinstance(fee_rules, dict):
        fee_rules = {}
    product_row = await session.get(ProductORM, payload.product_id)
    vendor_row = await session.get(VendorORM, product_row.vendor_id) if product_row else None
    if vendor_row is None:
        raise NotFoundError("Vendor not found")
    zone_rows = await SqlAlchemyServiceZoneRepository(session).list_active()
    dropoff_point = GeoPoint(payload.recipient_lat, payload.recipient_lng)
    if zone_rows and not any(zone.contains(dropoff_point) for zone in zone_rows):
        raise ValidationError("Recipient address is outside active service zones")
    prepay_point = (
        GeoPoint(payload.prepay_lat, payload.prepay_lng)
        if payload.prepay_lat is not None and payload.prepay_lng is not None
        else None
    )
    delivery_fee_centavos = calculate_delivery_fee_centavos(
        vendor_point=GeoPoint(vendor_row.lat, vendor_row.lng),
        dropoff_point=dropoff_point,
        window_start=payload.window_start,
        zones=zone_rows,
        rules=fee_rules,
        timezone_name=request.app.state.settings.timezone,
        prepay_point=prepay_point,
    )
    order = await service.place_cod_order(
        buyer_id=principal.user_id,
        idempotency_key=idempotency_key,
        product_id=payload.product_id,
        quantity=payload.quantity,
        payer_mode=payload.payer_mode,
        delivery_fee_centavos=delivery_fee_centavos,
        window_start=payload.window_start,
        window_end=payload.window_end,
        recipient_name=payload.recipient_name,
        recipient_address=payload.recipient_address,
        recipient_lat=payload.recipient_lat,
        recipient_lng=payload.recipient_lng,
        prepay_address=payload.prepay_address,
        prepay_lat=payload.prepay_lat,
        prepay_lng=payload.prepay_lng,
        delivery_notes=payload.delivery_notes,
        is_surprise=payload.is_surprise,
        hide_sender_name=payload.hide_sender_name,
        gift_message=payload.gift_message,
        expected_recipient_code=payload.expected_recipient_code,
        budget_max_centavos=payload.budget_max_centavos,
        recipient_accepted_cod=payload.recipient_accepted_cod,
        gift_request_id=payload.gift_request_id,
    )
    return (await _enrich_orders([order], session, include_buyer_pin=True))[0]


@router.get("/orders", response_model=list[OrderResponse])
async def list_my_orders(
    principal: AuthPrincipal = Depends(get_current_principal),
    session: AsyncSession = Depends(get_db_session),
    service: OrderService = Depends(get_order_service),
) -> list[OrderResponse]:
    orders = await service._orders.list_by_buyer(principal.user_id)
    return await _enrich_orders(orders, session, include_buyer_pin=True)


@router.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    principal: AuthPrincipal = Depends(get_current_principal),
    session: AsyncSession = Depends(get_db_session),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order = await service.get_order_for_buyer(buyer_id=principal.user_id, order_id=order_id)
    return (await _enrich_orders([order], session, include_buyer_pin=True))[0]


@router.get("/orders/{order_id}/track")
async def track_order_sse(
    order_id: UUID,
    principal: AuthPrincipal = Depends(get_current_principal),
    session: AsyncSession = Depends(get_db_session),
    service: OrderService = Depends(get_order_service),
) -> StreamingResponse:
    """SSE tracking stream; exposes live rider location ONLY after pickup (PRD FR-DEL-02)."""
    order = await service.get_order_for_buyer(buyer_id=principal.user_id, order_id=order_id)
    vendor = await session.get(VendorORM, order.vendor_id)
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
        "vendor_location": {"lat": vendor.lat, "lng": vendor.lng} if vendor else None,
        "recipient_location": {
            "lat": order.recipient_point.lat,
            "lng": order.recipient_point.lng,
        },
    }

    async def event_stream() -> AsyncIterator[str]:
        yield f"event: order_status\ndata: {json.dumps(snapshot)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/vendor/alerts")
async def list_vendor_alerts(
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    session: AsyncSession = Depends(get_db_session),
) -> list[dict[str, object]]:
    vendor = await SqlAlchemyVendorRepository(session).get_by_owner(principal.user_id)
    if vendor is None:
        return []
    rows = (
        (
            await session.execute(
                select(NotificationORM)
                .where(NotificationORM.user_id.in_([principal.user_id, vendor.owner_user_id]))
                .order_by(NotificationORM.created_at.desc())
                .limit(20)
            )
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": str(r.id),
            "channel": r.channel,
            "template": r.template,
            "status": r.status,
            "payload": r.payload,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/vendor/orders", response_model=list[OrderResponse])
async def list_vendor_orders(
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    session: AsyncSession = Depends(get_db_session),
) -> list[OrderResponse]:
    vendor = await SqlAlchemyVendorRepository(session).get_by_owner(principal.user_id)
    if vendor is None:
        return []
    orders = await SqlAlchemyOrderRepository(session).list_by_vendor(vendor.id)
    return await _enrich_orders(
        orders,
        session,
        include_rider_tracking=True,
        mask_recipient_privacy=True,
    )


@router.patch("/vendor/orders/{order_id}", response_model=OrderResponse)
async def update_vendor_order_status(
    order_id: UUID,
    payload: VendorOrderStatusRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    session: AsyncSession = Depends(get_db_session),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order = await service.vendor_transition(
        owner_user_id=principal.user_id,
        order_id=order_id,
        target_status=payload.status,
        reason=payload.reason,
    )
    return (await _enrich_orders([order], session, mask_recipient_privacy=True))[0]


@router.post("/vendor/orders/{order_id}/delay", response_model=OrderResponse)
async def report_vendor_order_delay(
    order_id: UUID,
    payload: VendorDelayRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    session: AsyncSession = Depends(get_db_session),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order, _ = await service.report_vendor_delay(
        owner_user_id=principal.user_id,
        order_id=order_id,
        delay_minutes=payload.delay_minutes,
        reason=payload.reason,
    )
    return (await _enrich_orders([order], session, mask_recipient_privacy=True))[0]


@router.post("/rider/jobs/{order_id}/pickup", response_model=OrderResponse)
async def rider_pickup_order(
    order_id: UUID,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    session: AsyncSession = Depends(get_db_session),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order = await service.rider_pickup(rider_user_id=principal.user_id, order_id=order_id)
    return (await _enrich_orders([order], session))[0]


@router.post("/rider/jobs/{order_id}/proof-photo", status_code=201)
async def upload_delivery_proof_photo(
    order_id: UUID,
    request: Request,
    file: UploadFile = File(...),
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: OrderService = Depends(get_order_service),
) -> dict[str, str]:
    await service._require_assigned_rider_and_order(principal.user_id, order_id)
    photo_url = await save_uploaded_file(
        settings=request.app.state.settings,
        bucket="proofs",
        prefix=str(order_id),
        file=file,
        allowed_types=PROOF_IMAGE_TYPES,
    )
    return {"photo_url": photo_url}


@router.get("/uploads/proofs/{filename}")
async def get_delivery_proof_photo(
    filename: str,
    request: Request,
) -> Response:
    content, media_type = await read_uploaded_file(
        settings=request.app.state.settings,
        bucket="proofs",
        filename=filename,
    )
    return Response(content, media_type=media_type)


@router.post("/rider/jobs/{order_id}/deliver", response_model=OrderResponse)
async def rider_deliver_order(
    order_id: UUID,
    payload: DeliverOrderRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    session: AsyncSession = Depends(get_db_session),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order, _ = await service.rider_deliver(
        rider_user_id=principal.user_id,
        order_id=order_id,
        photo_url=payload.photo_url,
        recipient_code=payload.recipient_code,
    )
    return (await _enrich_orders([order], session))[0]


@router.post("/rider/jobs/{order_id}/fail", response_model=OrderResponse)
async def rider_report_delivery_issue(
    order_id: UUID,
    payload: DeliveryIssueRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    session: AsyncSession = Depends(get_db_session),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order, _ = await service.rider_report_delivery_issue(
        rider_user_id=principal.user_id,
        order_id=order_id,
        outcome=payload.outcome,
        reason=payload.reason,
        contact_attempts=payload.contact_attempts,
        waited_minutes=payload.waited_minutes,
        return_to_vendor=payload.return_to_vendor,
        no_cash_available=payload.no_cash_available,
    )
    return (await _enrich_orders([order], session))[0]

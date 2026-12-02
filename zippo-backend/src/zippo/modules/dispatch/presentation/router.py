"""FastAPI inbound HTTP adapter for /v1/rider/* and /v1/zones endpoints."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from zippo.modules.cash.infrastructure.models import CodCollectionORM, RiderCashBalanceORM
from zippo.modules.catalog.infrastructure.models import ProductORM, VendorORM
from zippo.modules.dispatch.application.use_cases import DispatchService
from zippo.modules.admin.infrastructure import load_active_config_payload
from zippo.modules.dispatch.domain.models import AssignmentStatus
from zippo.modules.dispatch.infrastructure.models import DeliveryAssignmentORM
from zippo.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyDeliveryAssignmentRepository,
    SqlAlchemyDispatchOfferRepository,
    SqlAlchemyRiderDocumentRepository,
    SqlAlchemyRiderLocationRepository,
    SqlAlchemyRiderRepository,
    SqlAlchemyRiderShiftRepository,
    SqlAlchemyServiceZoneRepository,
)
from zippo.modules.identity.domain.models import UserRole
from zippo.modules.identity.infrastructure.models import UserORM
from zippo.modules.identity.presentation.dependencies import (
    AuthPrincipal,
    get_db_session,
    get_event_bus,
    require_roles,
)
from zippo.modules.intelligence.domain.m3_optimizer import RoadFactorTravelTimeAdapter
from zippo.modules.orders.domain.state_machine import OrderStatus
from zippo.modules.orders.infrastructure.models import OrderEventORM, OrderORM
from zippo.shared.domain.exceptions import ConflictError, ForbiddenError, NotFoundError
from zippo.shared.domain.value_objects import uuid7
from zippo.shared.infrastructure.system_clock import SystemClock, Uuid7Generator
from zippo.shared.infrastructure.uploads import (
    DOCUMENT_TYPES,
    resolve_uploaded_file,
    save_uploaded_file,
)

router = APIRouter(prefix="/v1", tags=["dispatch"])


async def get_dispatch_service(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> DispatchService:
    settings = request.app.state.settings
    _, config = await load_active_config_payload(session)
    return DispatchService(
        riders=SqlAlchemyRiderRepository(session),
        rider_docs=SqlAlchemyRiderDocumentRepository(session),
        shifts=SqlAlchemyRiderShiftRepository(session),
        locations=SqlAlchemyRiderLocationRepository(session),
        zones=SqlAlchemyServiceZoneRepository(session),
        offers=SqlAlchemyDispatchOfferRepository(session),
        assignments=SqlAlchemyDeliveryAssignmentRepository(session),
        travel_times=getattr(request.app.state, "travel_times", RoadFactorTravelTimeAdapter()),
        clock=SystemClock(),
        ids=Uuid7Generator(),
        events=get_event_bus(request),
        offer_timeout_seconds=int(
            config.get("offer_timeout_seconds", settings.rider_offer_timeout_seconds)
        ),
        late_slack_threshold_seconds=settings.late_risk_slack_threshold_seconds,
    )


class RiderProfileRequest(BaseModel):
    full_name: str
    vehicle_type: str = "motorcycle"
    capacity_units: int = 4


class RiderProfileUpdateRequest(BaseModel):
    full_name: str | None = None
    vehicle_type: str | None = None
    capacity_units: int | None = None


class RiderDocumentRequest(BaseModel):
    doc_type: str = Field(min_length=1, max_length=64)
    file_url: str = Field(min_length=1, max_length=512)
    expires_at: datetime | None = None


class RiderShiftRequest(BaseModel):
    action: str = "start"  # start | end


class RiderLocationRequest(BaseModel):
    lat: float
    lng: float


class ServiceZoneResponse(BaseModel):
    id: UUID
    name: str
    base_fee_centavos: int
    polygon: list[tuple[float, float]] = []
    is_active: bool


class OfferResponse(BaseModel):
    id: UUID
    order_id: UUID
    status: str
    expires_at: datetime


@router.get("/zones", response_model=list[ServiceZoneResponse])
async def list_service_zones(
    service: DispatchService = Depends(get_dispatch_service),
) -> list[ServiceZoneResponse]:
    zones = await service.list_zones()
    return [
        ServiceZoneResponse(
            id=z.id,
            name=z.name,
            base_fee_centavos=z.base_fee.centavos,
            polygon=z.polygon,
            is_active=z.is_active,
        )
        for z in zones
    ]


@router.post("/rider/profile", status_code=201)
async def register_rider_profile(
    payload: RiderProfileRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, str]:
    rider = await service.register_rider(
        user_id=principal.user_id,
        full_name=payload.full_name,
        vehicle_type=payload.vehicle_type,
        capacity_units=payload.capacity_units,
    )
    return {"id": str(rider.id), "verification_status": rider.verification_status.value}


@router.post("/rider/shift")
async def manage_rider_shift(
    payload: RiderShiftRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, str]:
    if payload.action == "end":
        shift = await service.end_shift(user_id=principal.user_id)
    else:
        shift = await service.start_shift(user_id=principal.user_id)
    return {"shift_id": str(shift.id), "status": shift.status.value}


@router.post("/rider/location", status_code=202)
async def post_rider_location(
    payload: RiderLocationRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, str]:
    ping = await service.record_location(
        user_id=principal.user_id,
        lat=payload.lat,
        lng=payload.lng,
    )
    return {"ping_id": str(ping.id), "recorded_at": ping.recorded_at.isoformat()}


@router.get("/rider/profile")
async def get_rider_profile(
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    session: AsyncSession = Depends(get_db_session),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, object]:
    rider = await service._require_rider_by_user(principal.user_id)
    user = await session.get(UserORM, principal.user_id)
    docs = await service._rider_docs.list_by_rider(rider.id)
    return {
        "id": str(rider.id),
        "full_name": rider.full_name,
        "phone": user.phone if user else None,
        "vehicle_type": rider.vehicle_type,
        "capacity_units": rider.capacity_units,
        "verification_status": rider.verification_status.value,
        "documents": [
            {
                "id": str(d.id),
                "doc_type": d.doc_type,
                "file_url": d.file_url,
                "status": d.status.value,
                "expires_at": d.expires_at.isoformat() if d.expires_at else None,
            }
            for d in docs
        ],
    }


@router.patch("/rider/profile")
async def update_rider_profile(
    payload: RiderProfileUpdateRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, object]:
    rider = await service._require_rider_by_user(principal.user_id)
    if payload.full_name is not None and payload.full_name.strip():
        rider.full_name = payload.full_name.strip()
    if payload.vehicle_type is not None and payload.vehicle_type.strip():
        rider.vehicle_type = payload.vehicle_type.strip()
    if payload.capacity_units is not None and payload.capacity_units > 0:
        rider.capacity_units = payload.capacity_units
    await service._riders.save(rider)
    return {
        "id": str(rider.id),
        "full_name": rider.full_name,
        "vehicle_type": rider.vehicle_type,
        "capacity_units": rider.capacity_units,
        "verification_status": rider.verification_status.value,
    }


@router.get("/rider/documents")
async def list_rider_documents(
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: DispatchService = Depends(get_dispatch_service),
) -> list[dict[str, object]]:
    rider = await service._require_rider_by_user(principal.user_id)
    docs = await service._rider_docs.list_by_rider(rider.id)
    return [
        {
            "id": str(d.id),
            "doc_type": d.doc_type,
            "file_url": d.file_url,
            "status": d.status.value,
            "expires_at": d.expires_at.isoformat() if d.expires_at else None,
        }
        for d in docs
    ]


@router.post("/rider/documents", status_code=201)
async def submit_rider_document(
    payload: RiderDocumentRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, object]:
    doc = await service.submit_document(
        user_id=principal.user_id,
        doc_type=payload.doc_type,
        file_url=payload.file_url,
        expires_at=payload.expires_at,
    )
    return {
        "id": str(doc.id),
        "doc_type": doc.doc_type,
        "file_url": doc.file_url,
        "status": doc.status.value,
        "expires_at": doc.expires_at.isoformat() if doc.expires_at else None,
    }


@router.post("/rider/documents/upload", status_code=201)
async def upload_rider_document(
    request: Request,
    doc_type: str = Form(...),
    expires_at: datetime | None = Form(default=None),
    file: UploadFile = File(...),
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, object]:
    rider = await service._require_rider_by_user(principal.user_id)
    file_url = await save_uploaded_file(
        uploads_dir=request.app.state.settings.uploads_dir,
        bucket="rider-docs",
        prefix=str(rider.id),
        file=file,
        allowed_types=DOCUMENT_TYPES,
    )
    doc = await service.submit_document(
        user_id=principal.user_id,
        doc_type=doc_type,
        file_url=file_url,
        expires_at=expires_at,
    )
    return {
        "id": str(doc.id),
        "doc_type": doc.doc_type,
        "file_url": doc.file_url,
        "status": doc.status.value,
        "expires_at": doc.expires_at.isoformat() if doc.expires_at else None,
    }


@router.get("/uploads/rider-docs/{filename}")
async def get_rider_document_file(
    filename: str,
    request: Request,
) -> FileResponse:
    path, media_type = resolve_uploaded_file(
        uploads_dir=request.app.state.settings.uploads_dir,
        bucket="rider-docs",
        filename=filename,
    )
    return FileResponse(path, media_type=media_type)


@router.get("/rider/dashboard")
async def get_rider_dashboard(
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    session: AsyncSession = Depends(get_db_session),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, object]:
    rider = await service._require_rider_by_user(principal.user_id)
    shift = await service._shifts.get_active_shift(rider.id)
    latest_ping = await service._locations.get_latest(rider.id)
    offers = await service._offers.list_pending_for_rider(rider.id)
    assignments = await service._assignments.list_active_for_rider(rider.id)
    bal_row = await session.get(RiderCashBalanceORM, rider.id)
    carry_cap = bal_row.carry_cap_centavos if bal_row else 500_000
    cash_held = bal_row.balance_centavos if bal_row else 0

    # Completed assignments (for cash-pending check + history + today stats)
    completed_rows = (
        (
            await session.execute(
                select(DeliveryAssignmentORM)
                .where(
                    DeliveryAssignmentORM.rider_id == rider.id,
                    DeliveryAssignmentORM.status == AssignmentStatus.COMPLETED.value,
                )
                .order_by(DeliveryAssignmentORM.completed_at.desc())
            )
        )
        .scalars()
        .all()
    )
    # Available ready orders with no active assignment
    ready_orders = (
        (
            await session.execute(
                select(OrderORM).where(
                    OrderORM.status.in_(
                        [OrderStatus.READY.value, OrderStatus.NEEDS_DISPATCH.value]
                    )
                )
            )
        )
        .scalars()
        .all()
    )
    active_assigned_order_ids = {
        row.order_id
        for row in (
            await session.execute(
                select(DeliveryAssignmentORM).where(
                    DeliveryAssignmentORM.status == AssignmentStatus.ACTIVE.value
                )
            )
        )
        .scalars()
        .all()
    }
    available_orders = [o for o in ready_orders if o.id not in active_assigned_order_ids]

    order_ids = (
        {o.order_id for o in offers}
        | {a.order_id for a in assignments}
        | {c.order_id for c in completed_rows}
        | {o.id for o in available_orders}
    )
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
    vendor_ids = {o.vendor_id for o in orders_map.values()}
    vendors_map = (
        {
            v.id: v
            for v in (
                await session.execute(select(VendorORM).where(VendorORM.id.in_(vendor_ids)))
            )
            .scalars()
            .all()
        }
        if vendor_ids
        else {}
    )
    product_ids = {o.product_id for o in orders_map.values()}
    products_map = (
        {
            p.id: p
            for p in (
                await session.execute(select(ProductORM).where(ProductORM.id.in_(product_ids)))
            )
            .scalars()
            .all()
        }
        if product_ids
        else {}
    )
    contact_user_ids = {o.buyer_id for o in orders_map.values()} | {
        v.owner_user_id for v in vendors_map.values()
    }
    users_map = (
        {
            u.id: u
            for u in (
                await session.execute(select(UserORM).where(UserORM.id.in_(contact_user_ids)))
            )
            .scalars()
            .all()
        }
        if contact_user_ids
        else {}
    )
    collected_order_ids = (
        {
            cid
            for cid in (
                await session.execute(
                    select(CodCollectionORM.order_id).where(
                        CodCollectionORM.order_id.in_(order_ids)
                    )
                )
            )
            .scalars()
            .all()
        }
        if order_ids
        else set()
    )

    now_utc = datetime.now(UTC)

    def _order_summary(oid: UUID, *, mask_completed: bool = False) -> dict[str, object]:
        o = orders_map.get(oid)
        v = vendors_map.get(o.vendor_id) if o else None
        p = products_map.get(o.product_id) if o else None
        buyer_user = users_map.get(o.buyer_id) if o else None
        vendor_user = users_map.get(v.owner_user_id) if v else None
        win_end = (
            o.window_end if (o and o.window_end.tzinfo) else o.window_end.replace(tzinfo=UTC)
        ) if o else None
        fee_waived_est = bool(win_end and now_utc > (win_end + timedelta(minutes=15)))
        is_late_risk = bool(
            win_end
            and o
            and o.status in {OrderStatus.RIDER_ASSIGNED.value, OrderStatus.PICKED_UP.value}
            and (win_end - now_utc).total_seconds() < service._late_slack_threshold
        )
        collectible_c = (
            max(0, o.total_centavos - o.delivery_fee_centavos)
            if (o and fee_waived_est)
            else (o.total_centavos if o else 0)
        )
        is_active_for_contact = bool(
            o
            and o.status
            in {
                OrderStatus.RIDER_ASSIGNED.value,
                OrderStatus.PICKED_UP.value,
                OrderStatus.DELIVERED.value,
            }
        )
        masked_addr = (
            "Olongapo City (masked for recipient privacy)"
            if mask_completed
            else (o.recipient_address if o else "")
        )
        return {
            "order_code": o.order_code if o else str(oid)[:8],
            "order_status": o.status if o else "",
            "product_name": p.name if p else "",
            "quantity": o.quantity if o else 1,
            "is_food": p.is_food if p else False,
            "is_surprise": o.is_surprise if o else False,
            "hide_sender_name": o.hide_sender_name if o else False,
            "delivery_notes": o.delivery_notes if o else "",
            "buyer_phone": (
                buyer_user.phone if (is_active_for_contact and buyer_user) else None
            ),
            "vendor_phone": (
                vendor_user.phone if (is_active_for_contact and vendor_user) else None
            ),
            "vendor_name": v.shop_name if v else "",
            "vendor_area": v.area if v else "",
            "vendor_address": v.address_line if v else "",
            "vendor_lat": v.lat if v else None,
            "vendor_lng": v.lng if v else None,
            "recipient_name": o.recipient_name if o else "",
            "recipient_address": masked_addr,
            "recipient_lat": None if mask_completed else (o.recipient_lat if o else None),
            "recipient_lng": None if mask_completed else (o.recipient_lng if o else None),
            "prepay_address": o.prepay_address if o else "",
            "prepay_lat": o.prepay_lat if o else None,
            "prepay_lng": o.prepay_lng if o else None,
            "prepay_collected": oid in collected_order_ids,
            "window_start": o.window_start.isoformat() if o else None,
            "window_end": o.window_end.isoformat() if o else None,
            "delivery_fee_centavos": o.delivery_fee_centavos if o else 0,
            "total_centavos": o.total_centavos if o else 0,
            "collectible_centavos": collectible_c,
            "fee_waived_estimate": fee_waived_est,
            "is_late_risk": is_late_risk,
            "payer_mode": o.payer_mode if o else "buyer_dropoff",
        }

    # Keep delivered orders awaiting COD cash collection in active_assignments
    active_ids = {a.order_id for a in assignments}
    pending_cash_completed = [
        c
        for c in completed_rows
        if c.order_id not in active_ids
        and c.order_id in orders_map
        and orders_map[c.order_id].status == OrderStatus.DELIVERED.value
    ]
    history_rows = [
        c
        for c in completed_rows
        if not (
            c.order_id in orders_map
            and orders_map[c.order_id].status == OrderStatus.DELIVERED.value
        )
    ]

    today = now_utc.date()
    jobs_today = await service._assignments.count_today_for_rider(rider.id)
    waived_order_ids = (
        {
            cid
            for cid in (
                await session.execute(
                    select(CodCollectionORM.order_id).where(
                        CodCollectionORM.order_id.in_(order_ids),
                        CodCollectionORM.fee_waived.is_(True),
                    )
                )
            )
            .scalars()
            .all()
        }
        if order_ids
        else set()
    )
    earnings_today = sum(
        (
            orders_map[c.order_id].delivery_fee_centavos
            + orders_map[c.order_id].prepay_fee_centavos
            if c.order_id in orders_map
            and c.order_id not in waived_order_ids
            and orders_map[c.order_id].status
            in {OrderStatus.CASH_COLLECTED.value, OrderStatus.CASH_REMITTED.value}
            else 0
        )
        for c in history_rows
        if c.completed_at and c.completed_at.date() == today
    )

    active_payload = [
        {
            "id": str(a.id),
            "order_id": str(a.order_id),
            "status": a.status.value,
            **_order_summary(a.order_id),
        }
        for a in assignments
    ] + [
        {
            "id": str(c.id),
            "order_id": str(c.order_id),
            "status": c.status,
            **_order_summary(c.order_id),
        }
        for c in pending_cash_completed
    ]

    return {
        "rider_id": str(rider.id),
        "full_name": rider.full_name,
        "verification_status": rider.verification_status.value,
        "online": shift is not None,
        "current_location": (
            {
                "lat": latest_ping.point.lat,
                "lng": latest_ping.point.lng,
                "recorded_at": latest_ping.recorded_at.isoformat(),
            }
            if latest_ping is not None
            else None
        ),
        "jobs_today": jobs_today,
        "earnings_today_centavos": earnings_today,
        "cash_held_centavos": cash_held,
        "carry_cap_centavos": carry_cap,
        "carry_cap_blocked": cash_held >= carry_cap,
        "pending_offers": [
            {
                "id": str(o.id),
                "order_id": str(o.order_id),
                "status": o.status.value,
                "expires_at": o.expires_at.isoformat(),
                **_order_summary(o.order_id),
            }
            for o in offers
        ],
        "active_assignments": active_payload,
        "available_orders": [
            {
                "order_id": str(o.id),
                **_order_summary(o.id),
            }
            for o in available_orders
        ],
        "completed_jobs": [
            {
                "id": str(c.id),
                "order_id": str(c.order_id),
                "completed_at": c.completed_at.isoformat() if c.completed_at else None,
                **_order_summary(c.order_id, mask_completed=True),
            }
            for c in history_rows
        ],
    }


async def _assert_under_carry_cap(session: AsyncSession, rider_id: UUID) -> None:
    bal_row = await session.get(RiderCashBalanceORM, rider_id)
    if bal_row is not None and bal_row.balance_centavos >= bal_row.carry_cap_centavos:
        raise ForbiddenError(
            "Cash carry cap reached; submit cash remittance before accepting new jobs"
        )


@router.post("/rider/jobs/{order_id}/claim")
async def claim_ready_order(
    order_id: UUID,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    session: AsyncSession = Depends(get_db_session),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, str]:
    rider = await service._require_rider_by_user(principal.user_id)
    rider.assert_eligible_for_shift()
    await _assert_under_carry_cap(session, rider.id)
    if await service._shifts.get_active_shift(rider.id) is None:
        raise ConflictError("Go online before claiming a delivery")
    order_row = await session.get(OrderORM, order_id)
    if order_row is None:
        raise NotFoundError("Order not found")
    if order_row.status not in {OrderStatus.READY.value, OrderStatus.NEEDS_DISPATCH.value}:
        raise ConflictError("Order is not available to claim")
    if await service._assignments.get_active_for_order(order_id) is not None:
        raise ConflictError("Order already has an active rider assignment")

    assignment = await service.reassign_order(order_id=order_id, new_rider_id=rider.id)
    prev = order_row.status
    order_row.status = OrderStatus.RIDER_ASSIGNED.value
    session.add(
        OrderEventORM(
            id=uuid7(),
            order_id=order_id,
            from_status=prev,
            to_status=OrderStatus.RIDER_ASSIGNED.value,
            actor_id=principal.user_id,
            reason="Rider claimed available delivery",
            created_at=datetime.now(UTC),
        )
    )
    await session.flush()
    return {"assignment_id": str(assignment.id), "order_id": str(order_id)}


@router.get("/rider/offers", response_model=list[OfferResponse])
async def list_pending_offers(
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: DispatchService = Depends(get_dispatch_service),
) -> list[OfferResponse]:
    rider = await service._require_rider_by_user(principal.user_id)
    offers = await service._offers.list_pending_for_rider(rider.id)
    return [
        OfferResponse(
            id=o.id,
            order_id=o.order_id,
            status=o.status.value,
            expires_at=o.expires_at,
        )
        for o in offers
    ]


@router.post("/rider/offers/{offer_id}/accept")
async def accept_rider_offer(
    offer_id: UUID,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    session: AsyncSession = Depends(get_db_session),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, str]:
    rider = await service._require_rider_by_user(principal.user_id)
    await _assert_under_carry_cap(session, rider.id)
    assignment = await service.accept_offer(user_id=principal.user_id, offer_id=offer_id)
    order_row = await session.get(OrderORM, assignment.order_id)
    if order_row is not None and order_row.status in {
        OrderStatus.READY.value,
        OrderStatus.NEEDS_DISPATCH.value,
    }:
        prev = order_row.status
        order_row.status = OrderStatus.RIDER_ASSIGNED.value
        session.add(
            OrderEventORM(
                id=uuid7(),
                order_id=assignment.order_id,
                from_status=prev,
                to_status=OrderStatus.RIDER_ASSIGNED.value,
                actor_id=principal.user_id,
                reason="Rider accepted dispatch offer",
                created_at=datetime.now(UTC),
            )
        )
        await session.flush()
    return {"assignment_id": str(assignment.id), "order_id": str(assignment.order_id)}


@router.post("/rider/offers/{offer_id}/decline")
async def decline_rider_offer(
    offer_id: UUID,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    session: AsyncSession = Depends(get_db_session),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, object]:
    from zippo.modules.dispatch.application.coordinator import (
        candidate_fallback_riders_for_order,
    )

    existing = await service._offers.get_by_id(offer_id)
    fallback_ids = (
        await candidate_fallback_riders_for_order(session, service, existing.order_id)
        if existing is not None
        else []
    )
    offer = await service.decline_offer(
        user_id=principal.user_id,
        offer_id=offer_id,
        fallback_rider_ids=fallback_ids,
    )
    cascaded = bool(fallback_ids)
    if not cascaded:
        order_row = await session.get(OrderORM, offer.order_id)
        if order_row is not None and order_row.status == OrderStatus.READY.value:
            order_row.status = OrderStatus.NEEDS_DISPATCH.value
            session.add(
                OrderEventORM(
                    id=uuid7(),
                    order_id=offer.order_id,
                    from_status=OrderStatus.READY.value,
                    to_status=OrderStatus.NEEDS_DISPATCH.value,
                    actor_id=principal.user_id,
                    reason="No remaining candidate riders after decline; escalated to ops",
                    created_at=datetime.now(UTC),
                )
            )
            await session.flush()
    return {
        "offer_id": str(offer.id),
        "status": offer.status.value,
        "cascaded": cascaded,
    }


@router.get("/rider/events")
async def stream_rider_events(
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    session: AsyncSession = Depends(get_db_session),
    service: DispatchService = Depends(get_dispatch_service),
) -> StreamingResponse:
    """SSE snapshot stream for pending dispatch offers, active assignments, and carry-cap alerts."""
    rider = await service._require_rider_by_user(principal.user_id)
    shift = await service._shifts.get_active_shift(rider.id)
    offers = await service._offers.list_pending_for_rider(rider.id)
    assignments = await service._assignments.list_active_for_rider(rider.id)
    bal_row = await session.get(RiderCashBalanceORM, rider.id)
    carry_cap = bal_row.carry_cap_centavos if bal_row else 500_000
    cash_held = bal_row.balance_centavos if bal_row else 0
    snapshot = {
        "rider_id": str(rider.id),
        "online": shift is not None,
        "pending_offers_count": len(offers),
        "active_assignments_count": len(assignments),
        "carry_cap_blocked": cash_held >= carry_cap,
    }

    async def event_stream() -> AsyncIterator[str]:
        yield f"event: rider_snapshot\ndata: {json.dumps(snapshot)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")

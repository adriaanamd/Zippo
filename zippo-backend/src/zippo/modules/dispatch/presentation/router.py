"""FastAPI inbound HTTP adapter for /v1/rider/* and /v1/zones endpoints."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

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
from zippo.modules.identity.domain.models import UserRole
from zippo.modules.identity.presentation.dependencies import (
    AuthPrincipal,
    get_db_session,
    get_event_bus,
    require_roles,
)
from zippo.modules.intelligence.domain.m3_optimizer import RoadFactorTravelTimeAdapter
from zippo.shared.infrastructure.system_clock import SystemClock, Uuid7Generator

router = APIRouter(prefix="/v1", tags=["dispatch"])


def get_dispatch_service(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> DispatchService:
    settings = request.app.state.settings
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
        offer_timeout_seconds=settings.rider_offer_timeout_seconds,
        late_slack_threshold_seconds=settings.late_risk_slack_threshold_seconds,
    )


class RiderProfileRequest(BaseModel):
    full_name: str
    vehicle_type: str = "motorcycle"
    capacity_units: int = 4


class RiderShiftRequest(BaseModel):
    action: str = "start"  # start | end


class RiderLocationRequest(BaseModel):
    lat: float
    lng: float


class ServiceZoneResponse(BaseModel):
    id: UUID
    name: str
    base_fee_centavos: int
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


@router.get("/rider/dashboard")
async def get_rider_dashboard(
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, object]:
    rider = await service._require_rider_by_user(principal.user_id)
    shift = await service._shifts.get_active_shift(rider.id)
    offers = await service._offers.list_pending_for_rider(rider.id)
    assignments = await service._assignments.list_active_for_rider(rider.id)
    return {
        "rider_id": str(rider.id),
        "full_name": rider.full_name,
        "verification_status": rider.verification_status.value,
        "online": shift is not None,
        "pending_offers": [
            {"id": str(o.id), "order_id": str(o.order_id), "status": o.status.value}
            for o in offers
        ],
        "active_assignments": [
            {"id": str(a.id), "order_id": str(a.order_id), "status": a.status.value}
            for a in assignments
        ],
    }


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
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, str]:
    assignment = await service.accept_offer(user_id=principal.user_id, offer_id=offer_id)
    return {"assignment_id": str(assignment.id), "order_id": str(assignment.order_id)}


@router.post("/rider/offers/{offer_id}/decline")
async def decline_rider_offer(
    offer_id: UUID,
    principal: AuthPrincipal = Depends(require_roles(UserRole.RIDER)),
    service: DispatchService = Depends(get_dispatch_service),
) -> dict[str, str]:
    offer = await service.decline_offer(user_id=principal.user_id, offer_id=offer_id)
    return {"offer_id": str(offer.id), "status": offer.status.value}

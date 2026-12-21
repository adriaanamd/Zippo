"""Internal HTTP API exposed by mobility-api for core-api and worker."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from mobility_api.core_adapter import get_core_client
from mobility_api.modules.dispatch.application.coordinator import (
    auto_dispatch_ready_order,
    run_dispatch_and_late_risk_sweep,
)
from mobility_api.modules.dispatch.application.use_cases import DispatchService
from mobility_api.modules.dispatch.domain.models import AssignmentStatus
from mobility_api.modules.dispatch.infrastructure.models import (
    DeliveryAssignmentORM,
    RiderDocumentORM,
    RiderLocationORM,
    RiderShiftORM,
    ServiceZoneORM,
)
from mobility_api.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyDeliveryAssignmentRepository,
    SqlAlchemyDispatchOfferRepository,
    SqlAlchemyRiderDocumentRepository,
    SqlAlchemyRiderLocationRepository,
    SqlAlchemyRiderRepository,
    SqlAlchemyRiderShiftRepository,
    SqlAlchemyServiceZoneRepository,
)
from mobility_api.modules.intelligence.domain.m3_optimizer import RoadFactorTravelTimeAdapter
from mobility_api.modules.intelligence.infrastructure.repositories import (
    GiftRequestORM,
    RecommendationItemORM,
    RecommendationRunORM,
    SqlAlchemyRecommendationRunRepository,
)
from zippo_shared.domain.value_objects import GeoPoint
from zippo_shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo_shared.infrastructure.messaging import (
    NotificationEnqueueClient,
    PostgresJobQueueAdapter,
    SqlAlchemyNotificationRepository,
    StubNotificationSender,
)
from zippo_shared.infrastructure.system_clock import SystemClock, Uuid7Generator
from zippo_shared.internal_auth import require_internal_service_key

router = APIRouter(
    prefix="/internal/v1",
    tags=["internal-mobility"],
    dependencies=[Depends(require_internal_service_key)],
)


async def _internal_session(request: Request):
    session_factory = request.app.state.session_factory
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def _build_dispatch(request: Request, session: AsyncSession) -> DispatchService:
    settings = request.app.state.settings
    core_client = get_core_client(request)
    timeout = settings.rider_offer_timeout_seconds
    try:
        cfg_resp = await core_client.get_active_config()
        cfg_payload = cfg_resp.get("config", {})
        if isinstance(cfg_payload, dict):
            timeout = int(cfg_payload.get("offer_timeout_seconds", timeout))
    except Exception:
        pass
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
        events=getattr(request.app.state, "event_bus", InMemoryEventBus()),
        offer_timeout_seconds=timeout,
        late_slack_threshold_seconds=settings.late_risk_slack_threshold_seconds,
    )


class IdListBody(BaseModel):
    ids: list[UUID] = Field(default_factory=list)


class OrderIdListBody(BaseModel):
    order_ids: list[UUID] = Field(default_factory=list)


class AutoDispatchSnapshot(BaseModel):
    vendor_lat: float | None = None
    vendor_lng: float | None = None
    dropoff_lat: float | None = None
    dropoff_lng: float | None = None
    window_start: datetime | None = None
    window_end: datetime | None = None
    prepay_lat: float | None = None
    prepay_lng: float | None = None
    excluded_rider_ids: list[UUID] = Field(default_factory=list)


class ReassignBody(BaseModel):
    new_rider_id: UUID


class AssignmentPatchBody(BaseModel):
    status: str
    completed_at: datetime | None = None


class ZoneBody(BaseModel):
    name: str
    base_fee_centavos: int
    polygon: list[list[float]] = Field(default_factory=list)


def _serialize_rider(r) -> dict[str, Any]:
    return {
        "id": str(r.id),
        "user_id": str(r.user_id),
        "full_name": r.full_name,
        "vehicle_type": r.vehicle_type,
        "capacity_units": r.capacity_units,
        "verification_status": r.verification_status.value,
    }


def _serialize_assignment(a: DeliveryAssignmentORM) -> dict[str, Any]:
    return {
        "id": str(a.id),
        "order_id": str(a.order_id),
        "rider_id": str(a.rider_id),
        "status": a.status,
        "assigned_at": a.assigned_at.isoformat(),
        "completed_at": a.completed_at.isoformat() if a.completed_at else None,
    }


@router.get("/riders")
async def list_riders(session: AsyncSession = Depends(_internal_session)) -> dict[str, Any]:
    riders = await SqlAlchemyRiderRepository(session).list_all()
    return {"riders": [_serialize_rider(r) for r in riders]}


@router.get("/riders/online")
async def list_online_riders(
    request: Request,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    svc = await _build_dispatch(request, session)
    online = await svc.list_online_verified_riders()
    return {
        "riders": [
            {
                "rider_id": str(r.rider_id),
                "lat": r.location.lat,
                "lng": r.location.lng,
                "active_jobs": r.active_jobs,
                "jobs_today": r.jobs_today,
            }
            for r in online
        ]
    }


@router.get("/riders/by-user/{user_id}")
async def get_rider_by_user(
    user_id: UUID,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    rider = await SqlAlchemyRiderRepository(session).get_by_user(user_id)
    if rider is None:
        raise HTTPException(status_code=404, detail="Rider not found")
    return _serialize_rider(rider)


@router.get("/riders/{rider_id}")
async def get_rider(
    rider_id: UUID,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    rider = await SqlAlchemyRiderRepository(session).get_by_id(rider_id)
    if rider is None:
        raise HTTPException(status_code=404, detail="Rider not found")
    return _serialize_rider(rider)


@router.post("/riders/batch")
async def batch_riders(
    body: IdListBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    if not body.ids:
        return {"riders": []}
    riders = await SqlAlchemyRiderRepository(session).list_all()
    wanted = set(body.ids)
    return {"riders": [_serialize_rider(r) for r in riders if r.id in wanted]}


@router.post("/riders/{rider_id}/verify")
async def verify_rider(
    rider_id: UUID,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    repo = SqlAlchemyRiderRepository(session)
    doc_repo = SqlAlchemyRiderDocumentRepository(session)
    rider = await repo.get_by_id(rider_id)
    if rider is None:
        raise HTTPException(status_code=404, detail="Rider not found")
    rider.verify()
    await repo.save(rider)
    for doc in await doc_repo.list_by_rider(rider.id):
        if doc.status != rider.verification_status:
            doc.status = rider.verification_status
            await doc_repo.save(doc)
    return _serialize_rider(rider)


@router.post("/riders/{rider_id}/suspend")
async def suspend_rider(
    rider_id: UUID,
    request: Request,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    repo = SqlAlchemyRiderRepository(session)
    assign_repo = SqlAlchemyDeliveryAssignmentRepository(session)
    shift_repo = SqlAlchemyRiderShiftRepository(session)
    rider = await repo.get_by_id(rider_id)
    if rider is None:
        raise HTTPException(status_code=404, detail="Rider not found")
    if await assign_repo.list_active_for_rider(rider.id):
        raise HTTPException(
            status_code=409,
            detail="Reassign the rider's active delivery before suspension",
        )
    active_shift = await shift_repo.get_active_shift(rider.id)
    if active_shift is not None:
        svc = await _build_dispatch(request, session)
        await svc.end_shift(user_id=rider.user_id)
    rider.suspend()
    await repo.save(rider)
    return _serialize_rider(rider)


@router.get("/rider-docs")
async def list_rider_docs(session: AsyncSession = Depends(_internal_session)) -> dict[str, Any]:
    rows = (await session.execute(select(RiderDocumentORM))).scalars().all()
    return {
        "documents": [
            {
                "id": str(d.id),
                "rider_id": str(d.rider_id),
                "doc_type": d.doc_type,
                "file_url": d.file_url,
                "status": d.status,
            }
            for d in rows
        ]
    }


@router.get("/shifts")
async def list_all_shifts(session: AsyncSession = Depends(_internal_session)) -> dict[str, Any]:
    rows = (await session.execute(select(RiderShiftORM))).scalars().all()
    return {
        "shifts": [
            {
                "id": str(s.id),
                "rider_id": str(s.rider_id),
                "status": s.status,
                "started_at": s.started_at.isoformat(),
                "ended_at": s.ended_at.isoformat() if s.ended_at else None,
            }
            for s in rows
        ]
    }


@router.get("/shifts/active")
async def list_active_shifts(session: AsyncSession = Depends(_internal_session)) -> dict[str, Any]:
    rows = (
        (await session.execute(select(RiderShiftORM).where(RiderShiftORM.ended_at.is_(None))))
        .scalars()
        .all()
    )
    return {
        "shifts": [
            {
                "id": str(s.id),
                "rider_id": str(s.rider_id),
                "status": s.status,
                "started_at": s.started_at.isoformat(),
                "ended_at": None,
            }
            for s in rows
        ]
    }


@router.get("/riders/{rider_id}/latest-location")
async def get_latest_rider_location(
    rider_id: UUID,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    row = (
        await session.execute(
            select(RiderLocationORM)
            .where(RiderLocationORM.rider_id == rider_id)
            .order_by(RiderLocationORM.recorded_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if row is None:
        return {"location": None}
    return {
        "location": {
            "lat": row.lat,
            "lng": row.lng,
            "recorded_at": row.recorded_at.isoformat(),
        }
    }


@router.get("/zones")
async def list_zones(session: AsyncSession = Depends(_internal_session)) -> dict[str, Any]:
    zones = await SqlAlchemyServiceZoneRepository(session).list_active()
    return {
        "zones": [
            {
                "id": str(z.id),
                "name": z.name,
                "base_fee_centavos": z.base_fee.centavos,
                "polygon": [[lat, lng] for lat, lng in z.polygon],
                "is_active": z.is_active,
            }
            for z in zones
        ]
    }


@router.get("/zones/check")
async def check_zone(
    lat: float,
    lng: float,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    point = GeoPoint(lat=lat, lng=lng)
    zones = await SqlAlchemyServiceZoneRepository(session).list_active()
    zone = next((z for z in zones if z.contains(point)), None)
    return {
        "serviceable": zone is not None,
        "zone_id": str(zone.id) if zone else None,
        "zone_name": zone.name if zone else None,
        "base_fee_centavos": zone.base_fee.centavos if zone else None,
    }


@router.post("/zones", status_code=201)
async def create_zone(
    body: ZoneBody,
    request: Request,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    svc = await _build_dispatch(request, session)
    zone = await svc.create_zone(
        name=body.name,
        base_fee_centavos=body.base_fee_centavos,
        polygon=[(float(p[0]), float(p[1])) for p in body.polygon],
    )
    return {
        "id": str(zone.id),
        "name": zone.name,
        "base_fee_centavos": zone.base_fee.centavos,
        "polygon": [[lat, lng] for lat, lng in zone.polygon],
        "is_active": zone.is_active,
    }


@router.put("/zones/{zone_id}")
async def update_zone(
    zone_id: UUID,
    body: ZoneBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    zone = await session.get(ServiceZoneORM, zone_id)
    if zone is None:
        raise HTTPException(status_code=404, detail="Service zone not found")
    zone.name = body.name.strip()
    zone.base_fee_centavos = body.base_fee_centavos
    zone.polygon_geojson = [[float(p[0]), float(p[1])] for p in body.polygon]
    await session.flush()
    return {
        "id": str(zone.id),
        "name": zone.name,
        "base_fee_centavos": zone.base_fee_centavos,
        "polygon": zone.polygon_geojson,
        "is_active": zone.is_active,
    }


@router.get("/assignments")
async def list_all_assignments(
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    rows = (await session.execute(select(DeliveryAssignmentORM))).scalars().all()
    return {"assignments": [_serialize_assignment(a) for a in rows]}


@router.get("/assignments/active")
async def list_active_assignments(
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    rows = (
        (
            await session.execute(
                select(DeliveryAssignmentORM).where(
                    DeliveryAssignmentORM.status == AssignmentStatus.ACTIVE.value
                )
            )
        )
        .scalars()
        .all()
    )
    return {"assignments": [_serialize_assignment(a) for a in rows]}


@router.get("/assignments/by-order/{order_id}")
async def get_active_assignment_for_order(
    order_id: UUID,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    row = (
        await session.execute(
            select(DeliveryAssignmentORM).where(
                DeliveryAssignmentORM.order_id == order_id,
                DeliveryAssignmentORM.status == AssignmentStatus.ACTIVE.value,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Active assignment not found")
    return _serialize_assignment(row)


@router.post("/assignments/active-by-orders")
async def list_active_assignments_for_orders(
    body: OrderIdListBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    if not body.order_ids:
        return {"assignments": []}
    rows = (
        (
            await session.execute(
                select(DeliveryAssignmentORM).where(
                    DeliveryAssignmentORM.order_id.in_(body.order_ids),
                    DeliveryAssignmentORM.status == AssignmentStatus.ACTIVE.value,
                )
            )
        )
        .scalars()
        .all()
    )
    return {"assignments": [_serialize_assignment(a) for a in rows]}


@router.patch("/assignments/{assignment_id}")
async def patch_assignment(
    assignment_id: UUID,
    body: AssignmentPatchBody,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    row = await session.get(DeliveryAssignmentORM, assignment_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    row.status = body.status
    if body.completed_at is not None:
        row.completed_at = body.completed_at
    elif body.status == AssignmentStatus.COMPLETED.value and row.completed_at is None:
        row.completed_at = datetime.now(UTC)
    await session.flush()
    return _serialize_assignment(row)


@router.post("/dispatch/orders/{order_id}/auto-dispatch")
async def auto_dispatch_internal(
    order_id: UUID,
    request: Request,
    body: AutoDispatchSnapshot | None = None,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    svc = await _build_dispatch(request, session)
    if body is not None and (
        body.vendor_lat is not None
        and body.vendor_lng is not None
        and body.dropoff_lat is not None
        and body.dropoff_lng is not None
        and body.window_start is not None
        and body.window_end is not None
    ):
        prepay_pt = (
            GeoPoint(lat=body.prepay_lat, lng=body.prepay_lng)
            if body.prepay_lat is not None and body.prepay_lng is not None
            else None
        )
        offer = await svc.auto_dispatch_order(
            order_id=order_id,
            vendor_point=GeoPoint(lat=body.vendor_lat, lng=body.vendor_lng),
            dropoff_point=GeoPoint(lat=body.dropoff_lat, lng=body.dropoff_lng),
            window_start=body.window_start,
            window_end=body.window_end,
            prepay_cash_point=prepay_pt,
            excluded_rider_ids=set(body.excluded_rider_ids),
        )
        return {
            "order_id": str(order_id),
            "offer_id": str(offer.id) if offer else None,
            "rider_id": str(offer.rider_id) if offer else None,
            "escalated": offer is None,
        }

    offer = await auto_dispatch_ready_order(
        session,
        svc,
        order_id,
        core_client=get_core_client(request),
    )
    return {
        "order_id": str(order_id),
        "offer_id": str(offer.id) if offer else None,
        "rider_id": str(offer.rider_id) if offer else None,
        "escalated": offer is None,
    }


@router.post("/dispatch/orders/{order_id}/reassign")
async def reassign_internal(
    order_id: UUID,
    body: ReassignBody,
    request: Request,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    svc = await _build_dispatch(request, session)
    assignment = await svc.reassign_order(order_id=order_id, new_rider_id=body.new_rider_id)
    return {
        "id": str(assignment.id),
        "order_id": str(assignment.order_id),
        "rider_id": str(assignment.rider_id),
        "status": assignment.status.value,
        "assigned_at": assignment.assigned_at.isoformat(),
        "completed_at": assignment.completed_at.isoformat() if assignment.completed_at else None,
    }


@router.post("/dispatch/sweep")
async def sweep_internal(
    request: Request,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, int]:
    svc = await _build_dispatch(request, session)
    notifier = NotificationEnqueueClient(
        repo=SqlAlchemyNotificationRepository(session),
        sender=StubNotificationSender(),
        jobs=PostgresJobQueueAdapter(session),
        clock=SystemClock(),
        ids=Uuid7Generator(),
    )
    return await run_dispatch_and_late_risk_sweep(
        session,
        svc,
        core_client=get_core_client(request),
        notifier=notifier,
    )


@router.get("/intelligence/gift-requests/{gift_request_id}")
async def get_gift_request(
    gift_request_id: UUID,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    row = await session.get(GiftRequestORM, gift_request_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Gift request not found")
    return {
        "id": str(row.id),
        "buyer_id": str(row.buyer_id) if row.buyer_id else None,
        "budget_max_centavos": row.budget_max_centavos,
        "created_at": row.created_at.isoformat(),
        "form_started_at": row.form_started_at.isoformat() if row.form_started_at else None,
    }


@router.get("/intelligence/metrics-snapshot")
async def get_metrics_snapshot(
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    requests = (await session.execute(select(GiftRequestORM))).scalars().all()
    runs = (await session.execute(select(RecommendationRunORM))).scalars().all()
    items = (await session.execute(select(RecommendationItemORM))).scalars().all()
    return {
        "requests": [
            {
                "id": str(r.id),
                "budget_max_centavos": r.budget_max_centavos,
                "created_at": r.created_at.isoformat(),
                "form_started_at": r.form_started_at.isoformat() if r.form_started_at else None,
            }
            for r in requests
        ],
        "runs": [
            {"id": str(r.id), "gift_request_id": str(r.gift_request_id)}
            for r in runs
        ],
        "items": [
            {
                "run_id": str(i.run_id),
                "product_id": str(i.product_id),
                "vendor_id": str(i.vendor_id),
                "rank": i.rank,
                "clicked": i.clicked,
                "price_centavos": i.price_centavos,
            }
            for i in items
        ],
    }


@router.get("/intelligence/recent-runs")
async def get_recent_runs(
    limit: int = 25,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    runs = await SqlAlchemyRecommendationRunRepository(session).list_recent_runs(limit=limit)
    return {"runs": runs}


@router.get("/intelligence/vendors/{vendor_id}/recommendations")
async def get_vendor_recommendations(
    vendor_id: UUID,
    session: AsyncSession = Depends(_internal_session),
) -> dict[str, Any]:
    rows = (
        (
            await session.execute(
                select(RecommendationItemORM).where(RecommendationItemORM.vendor_id == vendor_id)
            )
        )
        .scalars()
        .all()
    )
    return {
        "items": [
            {
                "product_id": str(r.product_id),
                "clicked": r.clicked,
            }
            for r in rows
        ]
    }

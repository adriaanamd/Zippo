"""Unit tests for DispatchService (shifts, offer cascading, and late-risk alerts)."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from mobility_api.modules.dispatch.application.use_cases import DispatchService
from mobility_api.modules.dispatch.domain.models import (
    AssignmentStatus,
    DeliveryAssignment,
    DispatchOffer,
    OfferStatus,
    Rider,
    RiderDocument,
    RiderLocationPing,
    RiderShift,
    ServiceZone,
)
from mobility_api.modules.intelligence.domain.m3_optimizer import RoadFactorTravelTimeAdapter
from zippo_shared.domain.exceptions import ConflictError
from zippo_shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo_shared.infrastructure.system_clock import FixedClock, Uuid7Generator


class _MemRiderRepo:
    def __init__(self) -> None:
        self._items: dict[UUID, Rider] = {}

    async def get_by_id(self, rider_id: UUID) -> Rider | None:
        return self._items.get(rider_id)

    async def get_by_user(self, user_id: UUID) -> Rider | None:
        return next((r for r in self._items.values() if r.user_id == user_id), None)

    async def list_all(self) -> list[Rider]:
        return list(self._items.values())

    async def save(self, rider: Rider) -> None:
        self._items[rider.id] = rider


class _MemDocRepo:
    def __init__(self) -> None:
        self._items: list[RiderDocument] = []

    async def list_by_rider(self, rider_id: UUID) -> list[RiderDocument]:
        return [d for d in self._items if d.rider_id == rider_id]

    async def save(self, doc: RiderDocument) -> None:
        self._items.append(doc)


class _MemShiftRepo:
    def __init__(self) -> None:
        self._items: dict[UUID, RiderShift] = {}

    async def get_active_shift(self, rider_id: UUID) -> RiderShift | None:
        return next(
            (s for s in self._items.values() if s.rider_id == rider_id and s.is_active),
            None,
        )

    async def list_active_shifts(self) -> list[RiderShift]:
        return [s for s in self._items.values() if s.is_active]

    async def save(self, shift: RiderShift) -> None:
        self._items[shift.id] = shift


class _MemLocRepo:
    def __init__(self) -> None:
        self._latest: dict[UUID, RiderLocationPing] = {}

    async def record(self, ping: RiderLocationPing) -> None:
        self._latest[ping.rider_id] = ping

    async def get_latest(self, rider_id: UUID) -> RiderLocationPing | None:
        return self._latest.get(rider_id)


class _MemZoneRepo:
    def __init__(self) -> None:
        self._items: dict[UUID, ServiceZone] = {}

    async def list_active(self) -> list[ServiceZone]:
        return [z for z in self._items.values() if z.is_active]

    async def get_by_name(self, name: str) -> ServiceZone | None:
        return next((z for z in self._items.values() if z.name == name), None)

    async def save(self, zone: ServiceZone) -> None:
        self._items[zone.id] = zone


class _MemOfferRepo:
    def __init__(self) -> None:
        self._items: dict[UUID, DispatchOffer] = {}

    async def get_by_id(self, offer_id: UUID) -> DispatchOffer | None:
        return self._items.get(offer_id)

    async def list_pending_for_rider(self, rider_id: UUID) -> list[DispatchOffer]:
        return [
            o
            for o in self._items.values()
            if o.rider_id == rider_id and o.status == OfferStatus.PENDING
        ]

    async def list_for_order(self, order_id: UUID) -> list[DispatchOffer]:
        return [o for o in self._items.values() if o.order_id == order_id]

    async def save(self, offer: DispatchOffer) -> None:
        self._items[offer.id] = offer


class _MemAssignRepo:
    def __init__(self) -> None:
        self._items: dict[UUID, DeliveryAssignment] = {}

    async def get_active_for_order(self, order_id: UUID) -> DeliveryAssignment | None:
        return next(
            (
                a
                for a in self._items.values()
                if a.order_id == order_id and a.status == AssignmentStatus.ACTIVE
            ),
            None,
        )

    async def list_active_for_rider(self, rider_id: UUID) -> list[DeliveryAssignment]:
        return [
            a
            for a in self._items.values()
            if a.rider_id == rider_id and a.status == AssignmentStatus.ACTIVE
        ]

    async def count_today_for_rider(self, rider_id: UUID) -> int:
        return sum(1 for a in self._items.values() if a.rider_id == rider_id)

    async def save(self, assignment: DeliveryAssignment) -> None:
        self._items[assignment.id] = assignment


@pytest.mark.asyncio
async def test_offer_cascade_accept_and_late_warning() -> None:
    now = datetime(2026, 11, 28, 6, 0, tzinfo=UTC)
    clock = FixedClock(now)
    ids = Uuid7Generator()
    bus = InMemoryEventBus()
    rider_repo = _MemRiderRepo()
    svc = DispatchService(
        riders=rider_repo,
        rider_docs=_MemDocRepo(),
        shifts=_MemShiftRepo(),
        locations=_MemLocRepo(),
        zones=_MemZoneRepo(),
        offers=_MemOfferRepo(),
        assignments=_MemAssignRepo(),
        travel_times=RoadFactorTravelTimeAdapter(),
        clock=clock,
        ids=ids,
        events=bus,
    )

    u1, u2 = ids.next_id(), ids.next_id()
    r1 = await svc.register_rider(user_id=u1, full_name="Marco Dela Cruz")
    r2 = await svc.register_rider(user_id=u2, full_name="Paolo Reyes")
    r1.verify()
    r2.verify()
    await rider_repo.save(r1)
    await rider_repo.save(r2)

    await svc.start_shift(user_id=u1)
    await svc.start_shift(user_id=u2)
    with pytest.raises(ConflictError):
        await svc.start_shift(user_id=u1)

    await svc.record_location(user_id=u2, lat=14.835, lng=120.283)

    order_id = ids.next_id()
    o1 = await svc.send_offer(order_id=order_id, rider_id=r1.id)
    await svc.decline_offer(user_id=u1, offer_id=o1.id, fallback_rider_ids=[r2.id])

    pending_r2 = await svc._offers.list_pending_for_rider(r2.id)
    assert len(pending_r2) == 1
    assignment = await svc.accept_offer(user_id=u2, offer_id=pending_r2[0].id)
    assert assignment.rider_id == r2.id

    from zippo_shared.domain.value_objects import GeoPoint

    alert = await svc.evaluate_late_risk(
        order_id=order_id,
        rider_id=r2.id,
        dropoff_point=GeoPoint(14.865, 120.240),
        window_end=now + timedelta(minutes=10),
    )
    assert alert is not None
    assert any(e.event_type == "dispatch.late_warning" for e in bus.published)

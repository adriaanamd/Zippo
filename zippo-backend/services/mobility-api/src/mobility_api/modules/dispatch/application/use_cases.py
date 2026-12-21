"""Dispatch application use cases: shifts, GPS tracking, offers, and late-risk monitor."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from mobility_api.modules.dispatch.domain.models import (
    AssignmentStatus,
    DeliveryAssignment,
    DispatchOffer,
    Rider,
    RiderDocument,
    RiderLocationPing,
    RiderShift,
    RiderVerificationStatus,
    ServiceZone,
    ShiftStatus,
    build_offer_expiry,
)
from mobility_api.modules.dispatch.domain.ports import (
    DeliveryAssignmentRepository,
    DispatchOfferRepository,
    RiderDocumentRepository,
    RiderLocationRepository,
    RiderRepository,
    RiderShiftRepository,
    ServiceZoneRepository,
)
from mobility_api.modules.intelligence.domain.m3_optimizer import (
    CandidateRider,
    DeliveryOptimizer,
    DeliveryQuoteRequest,
    TravelTimeProvider,
)
from zippo_shared.application.events import DomainEvent
from zippo_shared.application.ports import Clock, EventPublisher, IdGenerator
from zippo_shared.domain.exceptions import ConflictError, ForbiddenError, NotFoundError
from zippo_shared.domain.value_objects import GeoPoint, Money


@dataclass(frozen=True, slots=True)
class LateRiskAlert:
    order_id: UUID
    rider_id: UUID
    predicted_eta: datetime
    window_end: datetime
    slack_seconds: int


class DispatchService:
    """Orchestrates rider lifecycle, shifts, location tracking, offers, and zones."""

    def __init__(
        self,
        *,
        riders: RiderRepository,
        rider_docs: RiderDocumentRepository,
        shifts: RiderShiftRepository,
        locations: RiderLocationRepository,
        zones: ServiceZoneRepository,
        offers: DispatchOfferRepository,
        assignments: DeliveryAssignmentRepository,
        travel_times: TravelTimeProvider,
        clock: Clock,
        ids: IdGenerator,
        events: EventPublisher,
        offer_timeout_seconds: int = 45,
        late_slack_threshold_seconds: int = 600,
    ) -> None:
        self._riders = riders
        self._rider_docs = rider_docs
        self._shifts = shifts
        self._locations = locations
        self._zones = zones
        self._offers = offers
        self._assignments = assignments
        self._travel_times = travel_times
        self._clock = clock
        self._ids = ids
        self._events = events
        self._offer_timeout = offer_timeout_seconds
        self._late_slack_threshold = late_slack_threshold_seconds

    async def register_rider(
        self,
        *,
        user_id: UUID,
        full_name: str,
        vehicle_type: str = "motorcycle",
        capacity_units: int = 4,
    ) -> Rider:
        if await self._riders.get_by_user(user_id) is not None:
            raise ConflictError("Rider profile already exists for this user")
        rider = Rider(
            id=self._ids.next_id(),
            user_id=user_id,
            full_name=full_name.strip(),
            vehicle_type=vehicle_type,
            capacity_units=capacity_units,
        )
        await self._riders.save(rider)
        return rider

    async def submit_document(
        self,
        *,
        user_id: UUID,
        doc_type: str,
        file_url: str,
        expires_at: datetime | None = None,
    ) -> RiderDocument:
        rider = await self._require_rider_by_user(user_id)
        doc = RiderDocument(
            id=self._ids.next_id(),
            rider_id=rider.id,
            doc_type=doc_type.strip(),
            file_url=file_url.strip(),
            status=RiderVerificationStatus.PENDING_DOCS,
            expires_at=expires_at,
        )
        await self._rider_docs.save(doc)
        return doc

    async def start_shift(self, *, user_id: UUID) -> RiderShift:
        rider = await self._require_rider_by_user(user_id)
        rider.assert_eligible_for_shift()
        active = await self._shifts.get_active_shift(rider.id)
        if active is not None:
            raise ConflictError("Rider already has an active shift")
        shift = RiderShift(
            id=self._ids.next_id(),
            rider_id=rider.id,
            status=ShiftStatus.ONLINE,
            started_at=self._clock.now(),
        )
        await self._shifts.save(shift)
        return shift

    async def end_shift(self, *, user_id: UUID) -> RiderShift:
        rider = await self._require_rider_by_user(user_id)
        active = await self._shifts.get_active_shift(rider.id)
        if active is None:
            raise NotFoundError("No active shift to end")
        if await self._assignments.list_active_for_rider(rider.id):
            raise ConflictError("Cannot end shift while an active delivery assignment exists")
        active.end(self._clock.now())
        await self._shifts.save(active)
        return active

    async def record_location(
        self,
        *,
        user_id: UUID,
        lat: float,
        lng: float,
    ) -> RiderLocationPing:
        rider = await self._require_rider_by_user(user_id)
        active = await self._shifts.get_active_shift(rider.id)
        if active is None:
            raise ConflictError("Rider must be on an active shift to post live location")
        ping = RiderLocationPing(
            id=self._ids.next_id(),
            rider_id=rider.id,
            point=GeoPoint(lat=lat, lng=lng),
            recorded_at=self._clock.now(),
        )
        await self._locations.record(ping)
        return ping

    async def send_offer(self, *, order_id: UUID, rider_id: UUID) -> DispatchOffer:
        now = self._clock.now()
        offer = DispatchOffer(
            id=self._ids.next_id(),
            order_id=order_id,
            rider_id=rider_id,
            expires_at=build_offer_expiry(now, self._offer_timeout),
        )
        await self._offers.save(offer)
        await self._events.publish(
            DomainEvent(
                event_type="dispatch.offer_sent",
                aggregate_id=order_id,
                payload={"offer_id": str(offer.id), "rider_id": str(rider_id)},
            )
        )
        return offer

    async def accept_offer(self, *, user_id: UUID, offer_id: UUID) -> DeliveryAssignment:
        rider = await self._require_rider_by_user(user_id)
        offer = await self._offers.get_by_id(offer_id)
        if offer is None or offer.rider_id != rider.id:
            raise NotFoundError("Dispatch offer not found")

        now = self._clock.now()
        offer.accept(now)
        await self._offers.save(offer)

        existing = await self._assignments.get_active_for_order(offer.order_id)
        if existing is not None:
            raise ConflictError("Order already has an active rider assignment")

        assignment = DeliveryAssignment(
            id=self._ids.next_id(),
            order_id=offer.order_id,
            rider_id=rider.id,
            assigned_at=now,
        )
        await self._assignments.save(assignment)
        await self._events.publish(
            DomainEvent(
                event_type="dispatch.offer_accepted",
                aggregate_id=offer.order_id,
                payload={"rider_id": str(rider.id), "assignment_id": str(assignment.id)},
            )
        )
        return assignment

    async def decline_offer(
        self,
        *,
        user_id: UUID,
        offer_id: UUID,
        fallback_rider_ids: list[UUID] | None = None,
    ) -> DispatchOffer:
        """Decline offer and cascade to next rider or escalate to ops (PRD 7.4)."""
        rider = await self._require_rider_by_user(user_id)
        offer = await self._offers.get_by_id(offer_id)
        if offer is None or offer.rider_id != rider.id:
            raise NotFoundError("Dispatch offer not found")
        offer.decline(self._clock.now())
        await self._offers.save(offer)

        prior_riders = {o.rider_id for o in await self._offers.list_for_order(offer.order_id)}
        next_rider = next(
            (rid for rid in (fallback_rider_ids or []) if rid not in prior_riders),
            None,
        )
        if next_rider is not None:
            await self.send_offer(order_id=offer.order_id, rider_id=next_rider)
        else:
            await self._events.publish(
                DomainEvent(
                    event_type="dispatch.escalation_needed",
                    aggregate_id=offer.order_id,
                    payload={"reason": "No remaining candidate riders after decline"},
                )
            )
        return offer

    async def evaluate_late_risk(
        self,
        *,
        order_id: UUID,
        rider_id: UUID,
        dropoff_point: GeoPoint,
        window_end: datetime,
    ) -> LateRiskAlert | None:
        """PRD 7.4 Late-risk monitor: check predicted slack vs threshold."""
        ping = await self._locations.get_latest(rider_id)
        if ping is None:
            return None
        eta_sec = await self._travel_times.estimate_seconds(ping.point, dropoff_point)
        from datetime import timedelta

        now = self._clock.now()
        predicted_eta = now + timedelta(seconds=eta_sec)
        slack_seconds = int((window_end - predicted_eta).total_seconds())
        if slack_seconds < self._late_slack_threshold:
            alert = LateRiskAlert(
                order_id=order_id,
                rider_id=rider_id,
                predicted_eta=predicted_eta,
                window_end=window_end,
                slack_seconds=slack_seconds,
            )
            await self._events.publish(
                DomainEvent(
                    event_type="dispatch.late_warning",
                    aggregate_id=order_id,
                    payload={
                        "rider_id": str(rider_id),
                        "slack_seconds": slack_seconds,
                        "predicted_eta": predicted_eta.isoformat(),
                    },
                )
            )
            return alert
        return None

    async def list_online_verified_riders(self) -> list[CandidateRider]:
        shifts = await self._shifts.list_active_shifts()
        result: list[CandidateRider] = []
        for shift in shifts:
            rider = await self._riders.get_by_id(shift.rider_id)
            if rider is None or rider.verification_status != RiderVerificationStatus.VERIFIED:
                continue
            ping = await self._locations.get_latest(rider.id)
            active_jobs = await self._assignments.list_active_for_rider(rider.id)
            today_count = await self._assignments.count_today_for_rider(rider.id)
            result.append(
                CandidateRider(
                    rider_id=rider.id,
                    current_point=ping.point if ping else GeoPoint(14.835, 120.283),
                    active_load_units=len(active_jobs),
                    capacity_units=rider.capacity_units,
                    recent_jobs_today=today_count,
                )
            )
        return result

    async def is_serviceable(self, area: str, point: GeoPoint | None = None) -> bool:
        zones = await self._zones.list_active()
        if not zones:
            return bool(area.strip())
        if point is not None:
            return any(z.contains(point) for z in zones)
        area_norm = area.strip().lower()
        return any(area_norm in z.name.lower() or z.is_active for z in zones)

    async def create_zone(
        self,
        *,
        name: str,
        base_fee_centavos: int,
        polygon: list[tuple[float, float]],
    ) -> ServiceZone:
        zone = ServiceZone(
            id=self._ids.next_id(),
            name=name.strip(),
            base_fee=Money(centavos=base_fee_centavos),
            polygon=polygon,
            is_active=True,
        )
        await self._zones.save(zone)
        return zone

    async def list_zones(self) -> list[ServiceZone]:
        return await self._zones.list_active()

    async def reassign_order(
        self,
        *,
        order_id: UUID,
        new_rider_id: UUID,
    ) -> DeliveryAssignment:
        now = self._clock.now()
        current = await self._assignments.get_active_for_order(order_id)
        if current is not None:
            current.mark_reassigned(now)
            await self._assignments.save(current)
        new_assignment = DeliveryAssignment(
            id=self._ids.next_id(),
            order_id=order_id,
            rider_id=new_rider_id,
            assigned_at=now,
            status=AssignmentStatus.ACTIVE,
        )
        await self._assignments.save(new_assignment)
        return new_assignment

    async def rank_candidate_riders_for_order(
        self,
        *,
        order_id: UUID,
        vendor_point: GeoPoint,
        dropoff_point: GeoPoint,
        window_start: datetime,
        window_end: datetime,
        prepay_cash_point: GeoPoint | None = None,
        excluded_rider_ids: set[UUID] | None = None,
    ) -> list[UUID]:
        """Rank online verified riders via M3 VRPTW feasibility, excluding prior/blocked riders."""
        online = await self.list_online_verified_riders()
        prior_riders = {o.rider_id for o in await self._offers.list_for_order(order_id)}
        blocked = (excluded_rider_ids or set()) | prior_riders
        eligible = [r for r in online if r.rider_id not in blocked]
        if not eligible:
            return []

        m3 = DeliveryOptimizer(self._travel_times)
        quote = await m3.evaluate_window(
            request=DeliveryQuoteRequest(
                order_id=order_id,
                vendor_point=vendor_point,
                dropoff_point=dropoff_point,
                prep_minutes=0,
                window_start=window_start,
                window_end=window_end,
                now=self._clock.now(),
                prepay_cash_point=prepay_cash_point,
            ),
            riders=eligible,
        )
        return [r.rider_id for r in quote.ranked_riders]

    async def auto_dispatch_order(
        self,
        *,
        order_id: UUID,
        vendor_point: GeoPoint,
        dropoff_point: GeoPoint,
        window_start: datetime,
        window_end: datetime,
        prepay_cash_point: GeoPoint | None = None,
        excluded_rider_ids: set[UUID] | None = None,
    ) -> DispatchOffer | None:
        """Send a dispatch offer to the best feasible rider, or return None if none qualify."""
        if await self._assignments.get_active_for_order(order_id) is not None:
            return None
        now = self._clock.now()
        existing_offers = await self._offers.list_for_order(order_id)
        for existing in existing_offers:
            if existing.status.value == "pending" and existing.expires_at > now:
                return existing

        ranked = await self.rank_candidate_riders_for_order(
            order_id=order_id,
            vendor_point=vendor_point,
            dropoff_point=dropoff_point,
            window_start=window_start,
            window_end=window_end,
            prepay_cash_point=prepay_cash_point,
            excluded_rider_ids=excluded_rider_ids,
        )
        if not ranked:
            await self._events.publish(
                DomainEvent(
                    event_type="dispatch.escalation_needed",
                    aggregate_id=order_id,
                    payload={"reason": "No feasible online rider available"},
                )
            )
            return None
        return await self.send_offer(order_id=order_id, rider_id=ranked[0])

    async def _require_rider_by_user(self, user_id: UUID) -> Rider:
        rider = await self._riders.get_by_user(user_id)
        if rider is None:
            raise ForbiddenError("No rider profile registered for this user")
        return rider

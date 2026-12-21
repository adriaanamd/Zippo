"""SQLAlchemy repository adapters for the dispatch bounded context."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from mobility_api.modules.dispatch.domain.models import (
    AssignmentStatus,
    DeliveryAssignment,
    DispatchOffer,
    OfferStatus,
    Rider,
    RiderDocument,
    RiderLocationPing,
    RiderShift,
    RiderVerificationStatus,
    ServiceZone,
    ShiftStatus,
)
from mobility_api.modules.dispatch.infrastructure.models import (
    DeliveryAssignmentORM,
    DispatchOfferORM,
    RiderDocumentORM,
    RiderLocationORM,
    RiderORM,
    RiderShiftORM,
    ServiceZoneORM,
)
from zippo_shared.domain.value_objects import GeoPoint, Money


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _utc_opt(dt: datetime | None) -> datetime | None:
    return _utc(dt) if dt is not None else None


class SqlAlchemyRiderRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, rider_id: UUID) -> Rider | None:
        row = await self._session.get(RiderORM, rider_id)
        return self._to_domain(row) if row else None

    async def get_by_user(self, user_id: UUID) -> Rider | None:
        stmt = select(RiderORM).where(RiderORM.user_id == user_id)
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return self._to_domain(row) if row else None

    async def list_all(self) -> list[Rider]:
        rows = (await self._session.execute(select(RiderORM))).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def save(self, rider: Rider) -> None:
        row = await self._session.get(RiderORM, rider.id)
        if row is None:
            self._session.add(
                RiderORM(
                    id=rider.id,
                    user_id=rider.user_id,
                    full_name=rider.full_name,
                    vehicle_type=rider.vehicle_type,
                    capacity_units=rider.capacity_units,
                    verification_status=rider.verification_status.value,
                    created_at=datetime.now(UTC),
                )
            )
        else:
            row.full_name = rider.full_name
            row.vehicle_type = rider.vehicle_type
            row.capacity_units = rider.capacity_units
            row.verification_status = rider.verification_status.value
        await self._session.flush()

    @staticmethod
    def _to_domain(row: RiderORM) -> Rider:
        return Rider(
            id=row.id,
            user_id=row.user_id,
            full_name=row.full_name,
            vehicle_type=row.vehicle_type,
            capacity_units=row.capacity_units,
            verification_status=RiderVerificationStatus(row.verification_status),
        )


class SqlAlchemyRiderDocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_rider(self, rider_id: UUID) -> list[RiderDocument]:
        stmt = select(RiderDocumentORM).where(RiderDocumentORM.rider_id == rider_id)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            RiderDocument(
                id=r.id,
                rider_id=r.rider_id,
                doc_type=r.doc_type,
                file_url=r.file_url,
                status=RiderVerificationStatus(r.status),
                expires_at=_utc_opt(r.expires_at),
            )
            for r in rows
        ]

    async def save(self, doc: RiderDocument) -> None:
        row = await self._session.get(RiderDocumentORM, doc.id)
        if row is None:
            self._session.add(
                RiderDocumentORM(
                    id=doc.id,
                    rider_id=doc.rider_id,
                    doc_type=doc.doc_type,
                    file_url=doc.file_url,
                    status=doc.status.value,
                    expires_at=doc.expires_at,
                )
            )
        else:
            row.status = doc.status.value
        await self._session.flush()


class SqlAlchemyRiderShiftRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_active_shift(self, rider_id: UUID) -> RiderShift | None:
        stmt = select(RiderShiftORM).where(
            RiderShiftORM.rider_id == rider_id,
            RiderShiftORM.ended_at.is_(None),
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return self._to_domain(row) if row else None

    async def list_active_shifts(self) -> list[RiderShift]:
        stmt = select(RiderShiftORM).where(RiderShiftORM.ended_at.is_(None))
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def save(self, shift: RiderShift) -> None:
        row = await self._session.get(RiderShiftORM, shift.id)
        if row is None:
            self._session.add(
                RiderShiftORM(
                    id=shift.id,
                    rider_id=shift.rider_id,
                    status=shift.status.value,
                    started_at=shift.started_at,
                    ended_at=shift.ended_at,
                )
            )
        else:
            row.status = shift.status.value
            row.ended_at = shift.ended_at
        await self._session.flush()

    @staticmethod
    def _to_domain(row: RiderShiftORM) -> RiderShift:
        return RiderShift(
            id=row.id,
            rider_id=row.rider_id,
            status=ShiftStatus(row.status),
            started_at=_utc(row.started_at),
            ended_at=_utc_opt(row.ended_at),
        )


class SqlAlchemyRiderLocationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def record(self, ping: RiderLocationPing) -> None:
        self._session.add(
            RiderLocationORM(
                id=ping.id,
                rider_id=ping.rider_id,
                lat=ping.point.lat,
                lng=ping.point.lng,
                recorded_at=ping.recorded_at,
            )
        )
        await self._session.flush()

    async def get_latest(self, rider_id: UUID) -> RiderLocationPing | None:
        stmt = (
            select(RiderLocationORM)
            .where(RiderLocationORM.rider_id == rider_id)
            .order_by(RiderLocationORM.recorded_at.desc())
            .limit(1)
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None
        return RiderLocationPing(
            id=row.id,
            rider_id=row.rider_id,
            point=GeoPoint(lat=row.lat, lng=row.lng),
            recorded_at=_utc(row.recorded_at),
        )


class SqlAlchemyServiceZoneRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_active(self) -> list[ServiceZone]:
        stmt = select(ServiceZoneORM).where(ServiceZoneORM.is_active.is_(True))
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def get_by_name(self, name: str) -> ServiceZone | None:
        stmt = select(ServiceZoneORM).where(ServiceZoneORM.name == name)
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return self._to_domain(row) if row else None

    async def save(self, zone: ServiceZone) -> None:
        row = await self._session.get(ServiceZoneORM, zone.id)
        poly_data = [[lat, lng] for lat, lng in zone.polygon]
        if row is None:
            self._session.add(
                ServiceZoneORM(
                    id=zone.id,
                    name=zone.name,
                    base_fee_centavos=zone.base_fee.centavos,
                    polygon_geojson=poly_data,
                    is_active=zone.is_active,
                )
            )
        else:
            row.name = zone.name
            row.base_fee_centavos = zone.base_fee.centavos
            row.polygon_geojson = poly_data
            row.is_active = zone.is_active
        await self._session.flush()

    @staticmethod
    def _to_domain(row: ServiceZoneORM) -> ServiceZone:
        return ServiceZone(
            id=row.id,
            name=row.name,
            base_fee=Money(centavos=row.base_fee_centavos),
            polygon=[(float(p[0]), float(p[1])) for p in row.polygon_geojson],
            is_active=row.is_active,
        )


class SqlAlchemyDispatchOfferRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, offer_id: UUID) -> DispatchOffer | None:
        row = await self._session.get(DispatchOfferORM, offer_id)
        return self._to_domain(row) if row else None

    async def list_pending_for_rider(self, rider_id: UUID) -> list[DispatchOffer]:
        now = datetime.now(UTC)
        stmt = select(DispatchOfferORM).where(
            DispatchOfferORM.rider_id == rider_id,
            DispatchOfferORM.status == OfferStatus.PENDING.value,
            DispatchOfferORM.expires_at > now,
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def list_for_order(self, order_id: UUID) -> list[DispatchOffer]:
        stmt = select(DispatchOfferORM).where(DispatchOfferORM.order_id == order_id)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def save(self, offer: DispatchOffer) -> None:
        row = await self._session.get(DispatchOfferORM, offer.id)
        if row is None:
            self._session.add(
                DispatchOfferORM(
                    id=offer.id,
                    order_id=offer.order_id,
                    rider_id=offer.rider_id,
                    status=offer.status.value,
                    expires_at=offer.expires_at,
                    responded_at=offer.responded_at,
                )
            )
        else:
            row.status = offer.status.value
            row.responded_at = offer.responded_at
        await self._session.flush()

    @staticmethod
    def _to_domain(row: DispatchOfferORM) -> DispatchOffer:
        return DispatchOffer(
            id=row.id,
            order_id=row.order_id,
            rider_id=row.rider_id,
            status=OfferStatus(row.status),
            expires_at=_utc(row.expires_at),
            responded_at=_utc_opt(row.responded_at),
        )


class SqlAlchemyDeliveryAssignmentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_active_for_order(self, order_id: UUID) -> DeliveryAssignment | None:
        stmt = select(DeliveryAssignmentORM).where(
            DeliveryAssignmentORM.order_id == order_id,
            DeliveryAssignmentORM.status == AssignmentStatus.ACTIVE.value,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return self._to_domain(row) if row else None

    async def list_active_for_rider(self, rider_id: UUID) -> list[DeliveryAssignment]:
        stmt = select(DeliveryAssignmentORM).where(
            DeliveryAssignmentORM.rider_id == rider_id,
            DeliveryAssignmentORM.status == AssignmentStatus.ACTIVE.value,
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def count_today_for_rider(self, rider_id: UUID) -> int:
        now = datetime.now(UTC)
        start_of_day = datetime(now.year, now.month, now.day, tzinfo=UTC)
        stmt = select(func.count(DeliveryAssignmentORM.id)).where(
            DeliveryAssignmentORM.rider_id == rider_id,
            DeliveryAssignmentORM.assigned_at >= start_of_day,
            DeliveryAssignmentORM.status != AssignmentStatus.REASSIGNED.value,
        )
        return int((await self._session.execute(stmt)).scalar_one())

    async def save(self, assignment: DeliveryAssignment) -> None:
        row = await self._session.get(DeliveryAssignmentORM, assignment.id)
        if row is None:
            self._session.add(
                DeliveryAssignmentORM(
                    id=assignment.id,
                    order_id=assignment.order_id,
                    rider_id=assignment.rider_id,
                    status=assignment.status.value,
                    assigned_at=assignment.assigned_at,
                    completed_at=assignment.completed_at,
                )
            )
        else:
            row.status = assignment.status.value
            row.completed_at = assignment.completed_at
        await self._session.flush()

    @staticmethod
    def _to_domain(row: DeliveryAssignmentORM) -> DeliveryAssignment:
        return DeliveryAssignment(
            id=row.id,
            order_id=row.order_id,
            rider_id=row.rider_id,
            status=AssignmentStatus(row.status),
            assigned_at=_utc(row.assigned_at),
            completed_at=_utc_opt(row.completed_at),
        )

"""Dispatch outbound repository ports."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from mobility_api.modules.dispatch.domain.models import (
    DeliveryAssignment,
    DispatchOffer,
    Rider,
    RiderDocument,
    RiderLocationPing,
    RiderShift,
    ServiceZone,
)


class RiderRepository(Protocol):
    async def get_by_id(self, rider_id: UUID) -> Rider | None: ...

    async def get_by_user(self, user_id: UUID) -> Rider | None: ...

    async def list_all(self) -> list[Rider]: ...

    async def save(self, rider: Rider) -> None: ...


class RiderDocumentRepository(Protocol):
    async def list_by_rider(self, rider_id: UUID) -> list[RiderDocument]: ...

    async def save(self, doc: RiderDocument) -> None: ...


class RiderShiftRepository(Protocol):
    async def get_active_shift(self, rider_id: UUID) -> RiderShift | None: ...

    async def list_active_shifts(self) -> list[RiderShift]: ...

    async def save(self, shift: RiderShift) -> None: ...


class RiderLocationRepository(Protocol):
    async def record(self, ping: RiderLocationPing) -> None: ...

    async def get_latest(self, rider_id: UUID) -> RiderLocationPing | None: ...


class ServiceZoneRepository(Protocol):
    async def list_active(self) -> list[ServiceZone]: ...

    async def get_by_name(self, name: str) -> ServiceZone | None: ...

    async def save(self, zone: ServiceZone) -> None: ...


class DispatchOfferRepository(Protocol):
    async def get_by_id(self, offer_id: UUID) -> DispatchOffer | None: ...

    async def list_pending_for_rider(self, rider_id: UUID) -> list[DispatchOffer]: ...

    async def list_for_order(self, order_id: UUID) -> list[DispatchOffer]: ...

    async def save(self, offer: DispatchOffer) -> None: ...


class DeliveryAssignmentRepository(Protocol):
    async def get_active_for_order(self, order_id: UUID) -> DeliveryAssignment | None: ...

    async def list_active_for_rider(self, rider_id: UUID) -> list[DeliveryAssignment]: ...

    async def count_today_for_rider(self, rider_id: UUID) -> int: ...

    async def save(self, assignment: DeliveryAssignment) -> None: ...

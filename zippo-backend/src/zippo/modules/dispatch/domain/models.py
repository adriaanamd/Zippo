"""Dispatch domain entities: riders, shifts, serviceable zones, offers, and assignments."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID

from zippo.shared.domain.exceptions import ConflictError, ForbiddenError, ValidationError
from zippo.shared.domain.value_objects import GeoPoint, Money


class RiderVerificationStatus(StrEnum):
    PENDING_DOCS = "pending_docs"
    VERIFIED = "verified"
    SUSPENDED = "suspended"


class ShiftStatus(StrEnum):
    ONLINE = "online"
    ON_DELIVERY = "on_delivery"
    OFFLINE = "offline"


class OfferStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    EXPIRED = "expired"


class AssignmentStatus(StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"
    REASSIGNED = "reassigned"


@dataclass
class Rider:
    id: UUID
    user_id: UUID
    full_name: str
    vehicle_type: str = "motorcycle"
    capacity_units: int = 4
    verification_status: RiderVerificationStatus = RiderVerificationStatus.PENDING_DOCS

    def verify(self) -> None:
        self.verification_status = RiderVerificationStatus.VERIFIED

    def suspend(self) -> None:
        self.verification_status = RiderVerificationStatus.SUSPENDED

    def assert_eligible_for_shift(self) -> None:
        if self.verification_status != RiderVerificationStatus.VERIFIED:
            raise ForbiddenError("Rider documents must be verified before starting a shift")


@dataclass
class RiderDocument:
    id: UUID
    rider_id: UUID
    doc_type: str
    file_url: str
    status: RiderVerificationStatus = RiderVerificationStatus.PENDING_DOCS
    expires_at: datetime | None = None


@dataclass
class RiderShift:
    id: UUID
    rider_id: UUID
    status: ShiftStatus
    started_at: datetime
    ended_at: datetime | None = None

    @property
    def is_active(self) -> bool:
        return self.ended_at is None

    def end(self, now: datetime) -> None:
        if self.ended_at is not None:
            raise ConflictError("Shift is already ended")
        self.status = ShiftStatus.OFFLINE
        self.ended_at = now


@dataclass(frozen=True, slots=True)
class RiderLocationPing:
    id: UUID
    rider_id: UUID
    point: GeoPoint
    recorded_at: datetime


@dataclass
class ServiceZone:
    """Polygon-bounded serviceable delivery zone (PRD 7.4, 7.7, 9.4)."""

    id: UUID
    name: str
    base_fee: Money
    polygon: list[tuple[float, float]] = field(default_factory=list)  # [(lat, lng), ...]
    is_active: bool = True

    def contains(self, point: GeoPoint) -> bool:
        """Ray-casting point-in-polygon check."""
        if not self.is_active or len(self.polygon) < 3:
            return False
        inside = False
        n = len(self.polygon)
        j = n - 1
        for i in range(n):
            xi, yi = self.polygon[i]
            xj, yj = self.polygon[j]
            intersects = ((yi > point.lng) != (yj > point.lng)) and (
                point.lat < (xj - xi) * (point.lng - yi) / ((yj - yi) or 1e-12) + xi
            )
            if intersects:
                inside = not inside
            j = i
        return inside


@dataclass
class DispatchOffer:
    """Time-bounded rider job offer (default 45s timeout per PRD 7.4)."""

    id: UUID
    order_id: UUID
    rider_id: UUID
    expires_at: datetime
    status: OfferStatus = OfferStatus.PENDING
    responded_at: datetime | None = None

    def accept(self, now: datetime) -> None:
        if self.status != OfferStatus.PENDING:
            raise ConflictError(f"Offer cannot be accepted from state '{self.status}'")
        if now > self.expires_at:
            self.status = OfferStatus.EXPIRED
            raise ConflictError("Dispatch offer has expired")
        self.status = OfferStatus.ACCEPTED
        self.responded_at = now

    def decline(self, now: datetime) -> None:
        if self.status != OfferStatus.PENDING:
            raise ConflictError(f"Offer cannot be declined from state '{self.status}'")
        self.status = OfferStatus.DECLINED
        self.responded_at = now


@dataclass
class DeliveryAssignment:
    id: UUID
    order_id: UUID
    rider_id: UUID
    assigned_at: datetime
    status: AssignmentStatus = AssignmentStatus.ACTIVE
    completed_at: datetime | None = None

    def complete(self, now: datetime) -> None:
        if self.status != AssignmentStatus.ACTIVE:
            raise ValidationError("Only active assignments can be completed")
        self.status = AssignmentStatus.COMPLETED
        self.completed_at = now

    def mark_reassigned(self, now: datetime) -> None:
        if self.status != AssignmentStatus.ACTIVE:
            raise ValidationError("Only active assignments can be reassigned")
        self.status = AssignmentStatus.REASSIGNED
        self.completed_at = now


def build_offer_expiry(now: datetime, timeout_seconds: int = 45) -> datetime:
    return now + timedelta(seconds=timeout_seconds)

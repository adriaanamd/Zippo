"""Pure cross-service DTOs serialized over internal HTTP between services."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time
from uuid import UUID

from zippo_shared.domain.enums import (
    AssignmentStatus,
    ProductTier,
    RiderVerificationStatus,
    ShiftStatus,
    VendorApprovalStatus,
)
from zippo_shared.domain.value_objects import GeoPoint, Money


@dataclass(frozen=True, slots=True)
class VendorHoursDTO:
    weekday: int
    open_time: time
    close_time: time
    is_closed: bool = False

    def is_open_at(self, moment_local: datetime) -> bool:
        if self.is_closed or moment_local.weekday() != self.weekday:
            return False
        t = moment_local.time()
        return self.open_time <= t <= self.close_time


@dataclass
class CatalogVendorDTO:
    id: UUID
    owner_user_id: UUID
    shop_name: str
    description: str
    area: str
    address_line: str
    point: GeoPoint
    hourly_capacity: int = 6
    is_local: bool = True
    is_open: bool = True
    approval_status: VendorApprovalStatus = VendorApprovalStatus.PENDING_REVIEW
    reliability_score: float = 1.0
    hours: list[VendorHoursDTO] = field(default_factory=list)
    logo_url: str | None = None

    def is_open_for_window(self, window_start_local: datetime) -> bool:
        if self.approval_status != VendorApprovalStatus.APPROVED or not self.is_open:
            return False
        if not self.hours:
            return True
        return any(h.is_open_at(window_start_local) for h in self.hours)


@dataclass
class CatalogProductDTO:
    id: UUID
    vendor_id: UUID
    category_name: str
    name: str
    description: str
    price: Money
    lead_time_minutes: int
    stock_qty: int
    tier: ProductTier = ProductTier.STANDARD
    is_food: bool = False
    allergen_info: str = ""
    occasion_tags: list[str] = field(default_factory=list)
    recipient_tags: list[str] = field(default_factory=list)
    style_tags: list[str] = field(default_factory=list)
    image_url: str | None = None
    is_active: bool = True
    impression_count: int = 0
    created_at: datetime | None = None


@dataclass
class RiderSummaryDTO:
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


@dataclass
class RiderShiftDTO:
    id: UUID
    rider_id: UUID
    status: ShiftStatus
    started_at: datetime
    ended_at: datetime | None = None


@dataclass
class ServiceZoneDTO:
    id: UUID
    name: str
    base_fee: Money
    polygon: list[tuple[float, float]] = field(default_factory=list)
    is_active: bool = True

    def contains(self, point: GeoPoint) -> bool:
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
class DeliveryAssignmentDTO:
    id: UUID
    order_id: UUID
    rider_id: UUID
    assigned_at: datetime
    status: AssignmentStatus = AssignmentStatus.ACTIVE
    completed_at: datetime | None = None

    def mark_completed(self, now: datetime) -> None:
        self.status = AssignmentStatus.COMPLETED
        self.completed_at = now

    def complete(self, now: datetime) -> None:
        self.mark_completed(now)

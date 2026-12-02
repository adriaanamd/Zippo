"""Catalog and Vendor domain entities and invariants (PRD 7.2, 7.3, 11)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time
from enum import StrEnum
from uuid import UUID

from zippo.shared.domain.exceptions import ConflictError, ValidationError
from zippo.shared.domain.value_objects import GeoPoint, Money


class VendorApprovalStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


class ProductTier(StrEnum):
    BUDGET = "budget"
    STANDARD = "standard"
    PREMIUM = "premium"


@dataclass(frozen=True, slots=True)
class VendorHours:
    """Operating hours for one weekday (0=Monday .. 6=Sunday)."""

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
class VendorDocument:
    id: UUID
    vendor_id: UUID
    doc_type: str
    file_url: str
    status: VendorApprovalStatus = VendorApprovalStatus.PENDING_REVIEW


@dataclass(frozen=True, slots=True)
class VendorMember:
    id: UUID
    vendor_id: UUID
    user_id: UUID
    role: str


@dataclass
class Vendor:
    """Vendor aggregate root (local Olongapo/Zambales shop)."""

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
    hours: list[VendorHours] = field(default_factory=list)
    logo_url: str | None = None
    payout_method: str = ""
    payout_account_name: str = ""
    payout_account_number: str = ""
    payout_cadence: str = "weekly"

    def approve(self) -> None:
        self.approval_status = VendorApprovalStatus.APPROVED

    def reject(self) -> None:
        self.approval_status = VendorApprovalStatus.REJECTED

    def suspend(self) -> None:
        self.approval_status = VendorApprovalStatus.SUSPENDED

    def is_open_for_window(self, window_start_local: datetime) -> bool:
        if self.approval_status != VendorApprovalStatus.APPROVED or not self.is_open:
            return False
        if not self.hours:
            return True
        return any(h.is_open_at(window_start_local) for h in self.hours)


@dataclass
class Product:
    """Gift catalog item aggregate root."""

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

    def __post_init__(self) -> None:
        if self.price.centavos <= 0:
            raise ValidationError("Product price must be greater than zero")
        if self.lead_time_minutes < 0:
            raise ValidationError("Lead time cannot be negative")
        if self.stock_qty < 0:
            raise ValidationError("Stock quantity cannot be negative")
        if self.is_food and not self.allergen_info.strip():
            # PRD 7.2 FR-BUY-03 & PRD 11 Food safety: mandatory allergen fields for food products
            raise ValidationError("Allergen information is mandatory for food items")

    def reserve_stock(self, quantity: int) -> None:
        if quantity <= 0:
            raise ValidationError("Quantity must be positive")
        if not self.is_active or self.stock_qty < quantity:
            raise ConflictError("Insufficient stock or product is inactive")
        self.stock_qty -= quantity

    def feature_vector(self) -> list[float]:
        """Deterministic 24-dim content vector for M2 cosine similarity (PRD 7.4)."""
        occasions = [
            "birthday",
            "anniversary",
            "graduation",
            "congratulations",
            "thank_you",
            "just_because",
        ]
        recipients = ["partner", "close_friend", "parent", "sibling", "colleague", "teacher"]
        categories = ["flowers", "cakes", "chocolates", "gift_sets", "pastries"]
        tiers = ["budget", "standard", "premium"]
        styles = ["warm", "sweet", "artisan", "classic"]

        occ_set = {t.lower().replace(" ", "_") for t in self.occasion_tags}
        rec_set = {t.lower().replace(" ", "_") for t in self.recipient_tags}
        style_set = {t.lower().replace(" ", "_") for t in self.style_tags}
        cat_norm = self.category_name.lower().replace(" ", "_")

        vec: list[float] = []
        vec.extend(1.0 if o in occ_set else 0.0 for o in occasions)
        vec.extend(1.0 if r in rec_set else 0.0 for r in recipients)
        vec.extend(1.0 if c == cat_norm else 0.0 for c in categories)
        vec.extend(1.0 if t == self.tier.value else 0.0 for t in tiers)
        vec.extend(1.0 if s in style_set else 0.0 for s in styles)
        return vec  # 6 + 6 + 5 + 3 + 4 = 24 dims matching pgvector vector(24)

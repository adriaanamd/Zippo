"""Value objects and result DTOs for M1 Gift Intelligence Filter (PRD 7.4)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from zippo_shared.domain.contracts import CatalogProductDTO as Product
from zippo_shared.domain.contracts import CatalogVendorDTO as Vendor
from zippo_shared.domain.enums import ProductTier
from zippo_shared.domain.value_objects import Money


@dataclass(frozen=True, slots=True)
class M1Weights:
    """Versioned scoring weights for M1 soft criteria (PRD 7.4)."""

    version: str = "m1-v1.0"
    w_occasion: float = 0.35
    w_recipient: float = 0.25
    w_tier: float = 0.15
    w_local: float = 0.15
    w_freshness: float = 0.10


@dataclass(frozen=True, slots=True)
class GiftFilterQuery:
    """Structured buyer gift request criteria."""

    occasion: str
    relationship: str
    age_band: str
    budget_max: Money
    delivery_area: str
    window_start: datetime
    window_end: datetime
    now: datetime
    estimated_delivery_minutes: int = 30
    zone_serviceable: bool = True
    preferred_tier: ProductTier | None = None
    form_started_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class M1ScoreBreakdown:
    occasion_match: float
    recipient_match: float
    tier_fit: float
    local_bonus: float
    freshness: float
    total: float


@dataclass(frozen=True, slots=True)
class M1Candidate:
    product: Product
    vendor: Vendor
    score: float
    breakdown: M1ScoreBreakdown
    explanation: str


@dataclass(frozen=True, slots=True)
class M1FilterResult:
    candidates: list[M1Candidate]
    relaxed_criteria: list[str] = field(default_factory=list)
    used_rule_fallback: bool = False

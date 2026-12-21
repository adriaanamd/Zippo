"""M1: Gift Intelligence Filter (PRD 7.4).

Hard constraints (never relaxed):
- price <= budget_max
- product is_active and stock_qty > 0
- vendor approved, open, and able to fulfill by requested window
- product lead_time + estimated delivery_minutes <= available time before window_end
- delivery point inside serviceable zone
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from zippo_shared.domain.contracts import (
    CatalogProductDTO as Product,
    CatalogVendorDTO as Vendor,
)
from zippo_shared.domain.enums import ProductTier
from zippo_shared.domain.exceptions import BudgetViolationError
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


class GiftIntelligenceFilter:
    """Pure domain service implementing PRD 7.4 M1."""

    def filter_and_rank(
        self,
        *,
        query: GiftFilterQuery,
        products: list[Product],
        vendors_by_id: dict[UUID, Vendor],
        weights: M1Weights | None = None,
    ) -> M1FilterResult:
        if not query.zone_serviceable:
            return M1FilterResult(candidates=[], relaxed_criteria=[])

        used_fallback = weights is None
        active_weights = weights or M1Weights(version="fallback-rules")

        local_window_start = (
            query.window_start.astimezone(ZoneInfo("Asia/Manila"))
            if query.window_start.tzinfo is not None
            else query.window_start
        )

        hard_survivors: list[tuple[Product, Vendor]] = []
        for product in products:
            # Never relax budget or operational hard constraints
            if not product.is_active or product.stock_qty <= 0:
                continue
            if product.price > query.budget_max:
                continue
            vendor = vendors_by_id.get(product.vendor_id)
            if vendor is None or not vendor.is_open_for_window(local_window_start):
                continue
            ready_and_delivered_at = query.now + timedelta(
                minutes=product.lead_time_minutes + query.estimated_delivery_minutes
            )
            if ready_and_delivered_at > query.window_end:
                continue
            hard_survivors.append((product, vendor))

        if not hard_survivors:
            return M1FilterResult(
                candidates=[],
                relaxed_criteria=[],
                used_rule_fallback=used_fallback,
            )

        relaxed: list[str] = []
        occ_norm = query.occasion.strip().lower()
        rec_norm = query.relationship.strip().lower()

        def matches_occ(p: Product) -> bool:
            if occ_norm in {"", "other"}:
                return True
            return any(t.strip().lower() == occ_norm for t in p.occasion_tags)

        def matches_rec(p: Product) -> bool:
            if not rec_norm:
                return True
            return any(t.strip().lower() == rec_norm for t in p.recipient_tags)

        pool = [(p, v) for (p, v) in hard_survivors if matches_occ(p) and matches_rec(p)]
        if len(pool) < 3:
            # Relaxation order per PRD 7.4: occasion first, then recipient; NEVER budget
            pool_no_occ = [(p, v) for (p, v) in hard_survivors if matches_rec(p)]
            if len(pool_no_occ) >= 3 or len(pool_no_occ) > len(pool):
                pool = pool_no_occ
                relaxed.append("occasion")
            if len(pool) < 3 and len(hard_survivors) > len(pool):
                pool = list(hard_survivors)
                if "occasion" not in relaxed:
                    relaxed.append("occasion")
                relaxed.append("recipient")

        candidates: list[M1Candidate] = []
        for product, vendor in pool:
            # Defense-in-depth invariant re-assertion in code (FR-M1-01)
            if product.price > query.budget_max:
                raise BudgetViolationError(
                    "Hard invariant violated: candidate exceeds budget_max",
                    details={"product_id": str(product.id), "price": product.price.centavos},
                )
            breakdown = self._score(
                product=product,
                vendor=vendor,
                query=query,
                weights=active_weights,
                occ_matched=matches_occ(product),
                rec_matched=matches_rec(product),
            )
            explanation = self._explain(
                query=query,
                occ_matched=matches_occ(product),
                rec_matched=matches_rec(product),
                vendor=vendor,
            )
            candidates.append(
                M1Candidate(
                    product=product,
                    vendor=vendor,
                    score=round(breakdown.total, 6),
                    breakdown=breakdown,
                    explanation=explanation,
                )
            )

        candidates.sort(key=lambda c: (-c.score, c.product.price.centavos, str(c.product.id)))
        return M1FilterResult(
            candidates=candidates,
            relaxed_criteria=relaxed,
            used_rule_fallback=used_fallback,
        )

    @staticmethod
    def _score(
        *,
        product: Product,
        vendor: Vendor,
        query: GiftFilterQuery,
        weights: M1Weights,
        occ_matched: bool,
        rec_matched: bool,
    ) -> M1ScoreBreakdown:
        occ_score = 1.0 if occ_matched else 0.0
        rec_score = 1.0 if rec_matched else 0.0
        inferred_tier = query.preferred_tier
        if inferred_tier is None:
            if query.budget_max.centavos <= 35_000:
                inferred_tier = ProductTier.BUDGET
            elif query.budget_max.centavos <= 75_000:
                inferred_tier = ProductTier.STANDARD
            else:
                inferred_tier = ProductTier.PREMIUM
        tier_score = 1.0 if product.tier == inferred_tier else 0.4
        local_score = 1.0 if vendor.is_local else 0.0
        freshness_score = 1.0
        if product.created_at is not None:
            age_days = max(0.0, (query.now - product.created_at).total_seconds() / 86400.0)
            freshness_score = max(0.2, 1.0 - min(age_days, 30.0) / 30.0)

        total = (
            weights.w_occasion * occ_score
            + weights.w_recipient * rec_score
            + weights.w_tier * tier_score
            + weights.w_local * local_score
            + weights.w_freshness * freshness_score
        ) * vendor.reliability_score
        return M1ScoreBreakdown(
            occasion_match=occ_score,
            recipient_match=rec_score,
            tier_fit=tier_score,
            local_bonus=local_score,
            freshness=freshness_score,
            total=total,
        )

    @staticmethod
    def _explain(
        *,
        query: GiftFilterQuery,
        occ_matched: bool,
        rec_matched: bool,
        vendor: Vendor,
    ) -> str:
        parts: list[str] = []
        if occ_matched and query.occasion:
            parts.append(query.occasion.lower())
        if rec_matched and query.relationship:
            parts.append(query.relationship.lower())
        parts.append(f"under ₱{int(query.budget_max.pesos):,}")
        if vendor.is_local:
            parts.append(f"local {vendor.area}")
        return "Matches " + " + ".join(parts)

"""GiftIntelligenceFilter domain service orchestrating M1 constraints and scoring."""

from __future__ import annotations

from uuid import UUID

from mobility_api.modules.intelligence.domain.m1.constraints import (
    apply_soft_relaxation,
    filter_hard_constraints,
    matches_occasion,
    matches_recipient,
)
from mobility_api.modules.intelligence.domain.m1.models import (
    GiftFilterQuery,
    M1Candidate,
    M1FilterResult,
    M1ScoreBreakdown,
    M1Weights,
)
from mobility_api.modules.intelligence.domain.m1.scoring import (
    build_explanation,
    compute_score_breakdown,
)
from zippo_shared.domain.contracts import CatalogProductDTO as Product
from zippo_shared.domain.contracts import CatalogVendorDTO as Vendor
from zippo_shared.domain.exceptions import BudgetViolationError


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

        hard_survivors = filter_hard_constraints(
            query=query,
            products=products,
            vendors_by_id=vendors_by_id,
        )
        if not hard_survivors:
            return M1FilterResult(
                candidates=[],
                relaxed_criteria=[],
                used_rule_fallback=used_fallback,
            )

        occ_norm = query.occasion.strip().lower()
        rec_norm = query.relationship.strip().lower()
        pool, relaxed = apply_soft_relaxation(
            hard_survivors=hard_survivors,
            occ_norm=occ_norm,
            rec_norm=rec_norm,
        )

        candidates: list[M1Candidate] = []
        for product, vendor in pool:
            # Defense-in-depth invariant re-assertion in code (FR-M1-01)
            if product.price > query.budget_max:
                raise BudgetViolationError(
                    "Hard invariant violated: candidate exceeds budget_max",
                    details={"product_id": str(product.id), "price": product.price.centavos},
                )
            occ_matched = matches_occasion(product, occ_norm)
            rec_matched = matches_recipient(product, rec_norm)
            breakdown = self._score(
                product=product,
                vendor=vendor,
                query=query,
                weights=active_weights,
                occ_matched=occ_matched,
                rec_matched=rec_matched,
            )
            explanation = self._explain(
                query=query,
                occ_matched=occ_matched,
                rec_matched=rec_matched,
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
        return compute_score_breakdown(
            product=product,
            vendor=vendor,
            query=query,
            weights=weights,
            occ_matched=occ_matched,
            rec_matched=rec_matched,
        )

    @staticmethod
    def _explain(
        *,
        query: GiftFilterQuery,
        occ_matched: bool,
        rec_matched: bool,
        vendor: Vendor,
    ) -> str:
        return build_explanation(
            query=query,
            occ_matched=occ_matched,
            rec_matched=rec_matched,
            vendor=vendor,
        )

"""Soft-criteria scoring and human-readable explanations for M1 (PRD 7.4)."""

from __future__ import annotations

from mobility_api.modules.intelligence.domain.m1.models import (
    GiftFilterQuery,
    M1ScoreBreakdown,
    M1Weights,
)
from zippo_shared.domain.contracts import CatalogProductDTO as Product
from zippo_shared.domain.contracts import CatalogVendorDTO as Vendor
from zippo_shared.domain.enums import ProductTier


def infer_tier(query: GiftFilterQuery) -> ProductTier:
    """Infer target product tier from explicit preference or budget band."""
    if query.preferred_tier is not None:
        return query.preferred_tier
    if query.budget_max.centavos <= 35_000:
        return ProductTier.BUDGET
    if query.budget_max.centavos <= 75_000:
        return ProductTier.STANDARD
    return ProductTier.PREMIUM


def compute_score_breakdown(
    *,
    product: Product,
    vendor: Vendor,
    query: GiftFilterQuery,
    weights: M1Weights,
    occ_matched: bool,
    rec_matched: bool,
) -> M1ScoreBreakdown:
    """Compute weighted M1 soft-criteria score scaled by vendor reliability."""
    occ_score = 1.0 if occ_matched else 0.0
    rec_score = 1.0 if rec_matched else 0.0
    tier_score = 1.0 if product.tier == infer_tier(query) else 0.4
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


def build_explanation(
    *,
    query: GiftFilterQuery,
    occ_matched: bool,
    rec_matched: bool,
    vendor: Vendor,
) -> str:
    """Build concise buyer-facing match explanation."""
    parts: list[str] = []
    if occ_matched and query.occasion:
        parts.append(query.occasion.lower())
    if rec_matched and query.relationship:
        parts.append(query.relationship.lower())
    parts.append(f"under ₱{int(query.budget_max.pesos):,}")
    if vendor.is_local:
        parts.append(f"local {vendor.area}")
    return "Matches " + " + ".join(parts)

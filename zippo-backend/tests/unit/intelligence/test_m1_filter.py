"""Unit tests for M1 Gift Intelligence Filter (budget-safe hard constraints & relaxation)."""

from datetime import UTC, datetime, timedelta

from core_api.modules.catalog.domain.models import Product, ProductTier, Vendor
from mobility_api.modules.intelligence.domain.m1_filter import (
    GiftFilterQuery,
    GiftIntelligenceFilter,
    M1Weights,
)
from zippo_shared.domain.value_objects import GeoPoint, Money, uuid7


def _vendor(name: str = "Harbor Blooms", *, local: bool = True) -> Vendor:
    v = Vendor(
        id=uuid7(),
        owner_user_id=uuid7(),
        shop_name=name,
        description="",
        area="East Bajac-Bajac",
        address_line="12 Rizal Ave",
        point=GeoPoint(14.835, 120.283),
        is_local=local,
    )
    v.approve()
    return v


def test_m1_never_returns_above_budget_and_relaxes_occasion_first() -> None:
    now = datetime(2026, 11, 28, 4, 0, tzinfo=UTC)
    v = _vendor()
    p_match = Product(
        id=uuid7(),
        vendor_id=v.id,
        category_name="Flowers",
        name="Blush Bouquet",
        description="",
        price=Money.from_pesos(480),
        lead_time_minutes=30,
        stock_qty=5,
        occasion_tags=["Birthday"],
        recipient_tags=["Close friend"],
    )
    p_rec_only = Product(
        id=uuid7(),
        vendor_id=v.id,
        category_name="Chocolates",
        name="Cacao Box",
        description="",
        price=Money.from_pesos(395),
        lead_time_minutes=20,
        stock_qty=5,
        occasion_tags=["Thank you"],
        recipient_tags=["Close friend"],
    )
    p_general = Product(
        id=uuid7(),
        vendor_id=v.id,
        category_name="Pastries",
        name="Butter Cookie Tin",
        description="",
        price=Money.from_pesos(260),
        lead_time_minutes=15,
        stock_qty=5,
        tier=ProductTier.BUDGET,
        occasion_tags=["Thank you"],
        recipient_tags=["Colleague"],
    )
    p_over_budget = Product(
        id=uuid7(),
        vendor_id=v.id,
        category_name="Flowers",
        name="Classic Red Roses",
        description="",
        price=Money.from_pesos(920),
        lead_time_minutes=30,
        stock_qty=5,
        occasion_tags=["Birthday"],
        recipient_tags=["Close friend"],
    )

    query = GiftFilterQuery(
        occasion="Birthday",
        relationship="Close friend",
        age_band="18-24",
        budget_max=Money.from_pesos(500),
        delivery_area="East Bajac-Bajac",
        window_start=now + timedelta(hours=2),
        window_end=now + timedelta(hours=3),
        now=now,
    )
    res = GiftIntelligenceFilter().filter_and_rank(
        query=query,
        products=[p_match, p_rec_only, p_general, p_over_budget],
        vendors_by_id={v.id: v},
        weights=M1Weights(),
    )
    assert all(c.product.price <= query.budget_max for c in res.candidates)
    assert p_over_budget.id not in {c.product.id for c in res.candidates}
    assert res.relaxed_criteria == ["occasion", "recipient"]
    assert res.candidates[0].product.id == p_match.id


def test_m1_rule_fallback_when_weights_missing() -> None:
    now = datetime(2026, 11, 28, 4, 0, tzinfo=UTC)
    v = _vendor()
    p = Product(
        id=uuid7(),
        vendor_id=v.id,
        category_name="Flowers",
        name="Budget Posy",
        description="",
        price=Money.from_pesos(300),
        lead_time_minutes=20,
        stock_qty=3,
    )
    res = GiftIntelligenceFilter().filter_and_rank(
        query=GiftFilterQuery(
            occasion="Birthday",
            relationship="Parent",
            age_band="30-55",
            budget_max=Money.from_pesos(350),
            delivery_area="East Bajac-Bajac",
            window_start=now + timedelta(hours=2),
            window_end=now + timedelta(hours=3),
            now=now,
        ),
        products=[p],
        vendors_by_id={v.id: v},
        weights=None,
    )
    assert res.used_rule_fallback is True
    assert len(res.candidates) == 1

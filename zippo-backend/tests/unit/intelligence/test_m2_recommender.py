"""Unit tests for M2 content-based recommender and fairness constraints."""

import random
from datetime import UTC, datetime, timedelta

from core_api.modules.catalog.domain.models import Product, Vendor
from mobility_api.modules.intelligence.domain.m1_filter import (
    GiftFilterQuery,
    GiftIntelligenceFilter,
    M1Weights,
)
from mobility_api.modules.intelligence.domain.m2_recommender import ContentRecommender
from zippo_shared.domain.value_objects import GeoPoint, Money, uuid7


def _make_vendor(name: str) -> Vendor:
    v = Vendor(
        id=uuid7(),
        owner_user_id=uuid7(),
        shop_name=name,
        description="",
        area="East Bajac-Bajac",
        address_line="10 Rizal Ave",
        point=GeoPoint(14.835, 120.283),
    )
    v.approve()
    return v


def test_m2_enforces_diversity_and_excludes_recent_recipient_gifts() -> None:
    now = datetime(2026, 11, 28, 4, 0, tzinfo=UTC)
    v1 = _make_vendor("Harbor Blooms")
    v2 = _make_vendor("Mila's Bakehouse")
    v3 = _make_vendor("Subic Cacao Co.")

    p1 = Product(
        id=uuid7(),
        vendor_id=v1.id,
        category_name="Flowers",
        name="Blush Bouquet",
        description="",
        price=Money.from_pesos(480),
        lead_time_minutes=30,
        stock_qty=5,
        occasion_tags=["Birthday"],
        recipient_tags=["Close friend"],
        impression_count=100,
    )
    p2 = Product(
        id=uuid7(),
        vendor_id=v1.id,
        category_name="Flowers",
        name="Sunburst Bouquet",
        description="",
        price=Money.from_pesos(450),
        lead_time_minutes=30,
        stock_qty=5,
        occasion_tags=["Birthday"],
        recipient_tags=["Close friend"],
        impression_count=90,
    )
    p3 = Product(
        id=uuid7(),
        vendor_id=v2.id,
        category_name="Cakes",
        name="Mini Cake",
        description="",
        price=Money.from_pesos(520),
        lead_time_minutes=40,
        stock_qty=5,
        is_food=True,
        allergen_info="Dairy, wheat",
        occasion_tags=["Birthday"],
        recipient_tags=["Close friend"],
        impression_count=10,
    )
    p4 = Product(
        id=uuid7(),
        vendor_id=v3.id,
        category_name="Chocolates",
        name="Cacao Box",
        description="",
        price=Money.from_pesos(395),
        lead_time_minutes=20,
        stock_qty=5,
        is_food=True,
        allergen_info="Dairy",
        occasion_tags=["Birthday"],
        recipient_tags=["Close friend"],
        impression_count=0,
    )

    query = GiftFilterQuery(
        occasion="Birthday",
        relationship="Close friend",
        age_band="18-24",
        budget_max=Money.from_pesos(600),
        delivery_area="East Bajac-Bajac",
        window_start=now + timedelta(hours=2),
        window_end=now + timedelta(hours=3),
        now=now,
    )
    m1_res = GiftIntelligenceFilter().filter_and_rank(
        query=query,
        products=[p1, p2, p3, p4],
        vendors_by_id={v1.id: v1, v2.id: v2, v3.id: v3},
        weights=M1Weights(),
    )

    res = ContentRecommender().recommend(
        query=query,
        candidates=m1_res.candidates,
        excluded_product_ids={p2.id},
        epsilon=1.0,  # force exploration check when pool > 3
        rng=random.Random(42),
    )
    assert len(res.top_picks) == 3
    assert p2.id not in {r.candidate.product.id for r in res.top_picks}
    vendors = {r.candidate.vendor.id for r in res.top_picks}
    categories = {r.candidate.product.category_name for r in res.top_picks}
    assert len(vendors) >= 2
    assert len(categories) >= 2

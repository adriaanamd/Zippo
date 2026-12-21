"""PRD Section 18 Go/No-Go Invariant Test: 0 budget violations across 100,000 random requests."""

import random
from datetime import UTC, datetime, timedelta

from core_api.modules.catalog.domain.models import Product, ProductTier, Vendor
from mobility_api.modules.intelligence.domain.m1_filter import (
    GiftFilterQuery,
    GiftIntelligenceFilter,
    M1Weights,
)
from zippo_shared.domain.value_objects import GeoPoint, Money, uuid7


def test_m1_zero_budget_violations_across_100k_randomized_requests() -> None:
    rng = random.Random(20261128)
    now = datetime(2026, 11, 28, 4, 0, tzinfo=UTC)

    vendors: list[Vendor] = []
    for i in range(4):
        v = Vendor(
            id=uuid7(),
            owner_user_id=uuid7(),
            shop_name=f"Vendor-{i}",
            description="",
            area="East Bajac-Bajac",
            address_line="10 Rizal Ave",
            point=GeoPoint(14.835, 120.283),
            is_local=(i % 2 == 0),
        )
        v.approve()
        vendors.append(v)
    vendors_by_id = {v.id: v for v in vendors}

    occasions = ["Birthday", "Anniversary", "Graduation", "Thank you", "Just because"]
    relationships = ["Partner", "Close friend", "Parent", "Colleague"]
    tiers = [ProductTier.BUDGET, ProductTier.STANDARD, ProductTier.PREMIUM]

    products: list[Product] = []
    for i in range(24):
        products.append(
            Product(
                id=uuid7(),
                vendor_id=vendors[i % len(vendors)].id,
                category_name=["Flowers", "Cakes", "Chocolates", "Gift Sets", "Pastries"][i % 5],
                name=f"Gift-{i}",
                description="",
                price=Money(centavos=rng.randint(120, 2500) * 100),
                lead_time_minutes=rng.choice([10, 20, 45, 90, 120]),
                stock_qty=rng.choice([0, 3, 10]),
                tier=tiers[i % 3],
                occasion_tags=[rng.choice(occasions)],
                recipient_tags=[rng.choice(relationships)],
            )
        )

    m1 = GiftIntelligenceFilter()
    weights = M1Weights()
    window_start = now + timedelta(hours=3)
    window_end = now + timedelta(hours=4)

    for _ in range(100_000):
        budget = Money(centavos=rng.randint(100, 3000) * 100)
        query = GiftFilterQuery(
            occasion=rng.choice(occasions),
            relationship=rng.choice(relationships),
            age_band="18-24",
            budget_max=budget,
            delivery_area="East Bajac-Bajac",
            window_start=window_start,
            window_end=window_end,
            now=now,
        )
        res = m1.filter_and_rank(
            query=query,
            products=products,
            vendors_by_id=vendors_by_id,
            weights=weights,
        )
        for cand in res.candidates:
            assert cand.product.price <= budget

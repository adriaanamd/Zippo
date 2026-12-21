"""Unit tests for catalog domain entities and food allergen invariant."""

from datetime import UTC, datetime, time

import pytest

from core_api.modules.catalog.domain.models import (
    Product,
    ProductTier,
    Vendor,
    VendorApprovalStatus,
    VendorHours,
)
from zippo_shared.domain.exceptions import ConflictError, ValidationError
from zippo_shared.domain.value_objects import GeoPoint, Money, uuid7


def test_food_product_requires_allergen_info() -> None:
    with pytest.raises(ValidationError):
        Product(
            id=uuid7(),
            vendor_id=uuid7(),
            category_name="Cakes",
            name="Celebration Mini Cake",
            description="Moist chocolate sponge",
            price=Money.from_pesos(520),
            lead_time_minutes=120,
            stock_qty=5,
            is_food=True,
            allergen_info="",
        )


def test_product_stock_reservation_and_vendor_hours() -> None:
    vid = uuid7()
    vendor = Vendor(
        id=vid,
        owner_user_id=uuid7(),
        shop_name="Mila's Bakehouse",
        description="Local bakery",
        area="West Bajac-Bajac",
        address_line="12 Magsaysay Dr",
        point=GeoPoint(lat=14.832, lng=120.281),
        hours=[VendorHours(weekday=5, open_time=time(8, 0), close_time=time(19, 0))],
    )
    saturday_noon = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)  # 2026-11-28 is Saturday (weekday=5)
    assert not vendor.is_open_for_window(saturday_noon)
    vendor.approve()
    assert vendor.approval_status == VendorApprovalStatus.APPROVED
    assert vendor.is_open_for_window(saturday_noon)

    product = Product(
        id=uuid7(),
        vendor_id=vid,
        category_name="Pastries",
        name="Butter Cookie Tin",
        description="Crisp butter cookies",
        price=Money.from_pesos(260),
        lead_time_minutes=15,
        stock_qty=2,
        tier=ProductTier.BUDGET,
        is_food=True,
        allergen_info="Contains wheat, dairy, eggs",
        occasion_tags=["Thank you", "Birthday"],
        recipient_tags=["Close friend"],
        style_tags=["sweet", "classic"],
    )
    product.reserve_stock(2)
    assert product.stock_qty == 0
    with pytest.raises(ConflictError):
        product.reserve_stock(1)

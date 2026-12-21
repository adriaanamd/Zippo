"""Unit tests for CatalogService and CSV bulk importer."""

from datetime import UTC, datetime
from uuid import UUID

import pytest

from core_api.modules.catalog.application.use_cases import CatalogService
from core_api.modules.catalog.domain.models import Product, ProductTier, Vendor, VendorDocument
from zippo_shared.domain.exceptions import ValidationError
from zippo_shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo_shared.infrastructure.system_clock import FixedClock, Uuid7Generator


class _InMemoryVendorRepo:
    def __init__(self) -> None:
        self._items: dict[UUID, Vendor] = {}

    async def get_by_id(self, vendor_id: UUID) -> Vendor | None:
        return self._items.get(vendor_id)

    async def get_by_owner(self, owner_user_id: UUID) -> Vendor | None:
        return next((v for v in self._items.values() if v.owner_user_id == owner_user_id), None)

    async def list_all(self) -> list[Vendor]:
        return list(self._items.values())

    async def save(self, vendor: Vendor) -> None:
        self._items[vendor.id] = vendor


class _InMemoryVendorDocRepo:
    def __init__(self) -> None:
        self._items: list[VendorDocument] = []

    async def list_by_vendor(self, vendor_id: UUID) -> list[VendorDocument]:
        return [d for d in self._items if d.vendor_id == vendor_id]

    async def save(self, doc: VendorDocument) -> None:
        self._items.append(doc)


class _InMemoryProductRepo:
    def __init__(self) -> None:
        self._items: dict[UUID, Product] = {}

    async def get_by_id(self, product_id: UUID) -> Product | None:
        return self._items.get(product_id)

    async def list_by_vendor(self, vendor_id: UUID) -> list[Product]:
        return [p for p in self._items.values() if p.vendor_id == vendor_id]

    async def list_active_within_budget(self, *, budget_max_centavos: int) -> list[Product]:
        return [
            p
            for p in self._items.values()
            if p.is_active and p.price.centavos <= budget_max_centavos
        ]

    async def save(self, product: Product) -> None:
        self._items[product.id] = product

    async def increment_impressions(self, product_ids: list[UUID]) -> None:
        for pid in product_ids:
            if pid in self._items:
                self._items[pid].impression_count += 1


@pytest.mark.asyncio
async def test_vendor_product_creation_and_csv_import() -> None:
    ids = Uuid7Generator()
    svc = CatalogService(
        vendors=_InMemoryVendorRepo(),
        vendor_docs=_InMemoryVendorDocRepo(),
        products=_InMemoryProductRepo(),
        clock=FixedClock(datetime(2026, 11, 28, 10, 0, tzinfo=UTC)),
        ids=ids,
        events=InMemoryEventBus(),
    )
    owner_id = ids.next_id()
    vendor = await svc.register_vendor(
        owner_user_id=owner_id,
        shop_name="Harbor Blooms",
        description="Fresh local bouquets",
        area="East Bajac-Bajac",
        address_line="24 Rizal Ave",
        lat=14.835,
        lng=120.283,
    )
    assert vendor.shop_name == "Harbor Blooms"

    bouquet = await svc.create_product(
        owner_user_id=owner_id,
        category_name="Flowers",
        name="Blush Garden Bouquet",
        description="Seasonal pastel blooms",
        price_centavos=48000,
        lead_time_minutes=45,
        stock_qty=10,
        tier=ProductTier.STANDARD,
        occasion_tags=["Birthday", "Thank you"],
    )
    assert len(bouquet.feature_vector()) == 24

    csv_data = (
        "name,category,price_php,lead_time_minutes,stock_qty,"
        "tier,is_food,allergen_info,occasion_tags\n"
        "Cacao Keepsake Box,Chocolates,395,30,15,"
        "budget,true,Contains dairy and tree nuts,Birthday|Anniversary\n"
    )
    res = await svc.import_products_csv(owner_user_id=owner_id, csv_text=csv_data)
    assert res.imported_count == 1
    assert len(await svc.list_vendor_products(owner_user_id=owner_id)) == 2

    with pytest.raises(ValidationError):
        await svc.import_products_csv(owner_user_id=owner_id, csv_text="bad_col\n1\n")

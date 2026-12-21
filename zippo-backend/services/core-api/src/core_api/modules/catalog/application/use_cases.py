"""Catalog & Vendor application use cases (FR-VEN-01, FR-VEN-02, FR-VEN-06, FR-BUY-03)."""

from __future__ import annotations

from datetime import time
from uuid import UUID

from core_api.modules.catalog.application.csv_importer import CsvImportResult, parse_products_csv
from core_api.modules.catalog.domain.models import (
    Product,
    ProductTier,
    Vendor,
    VendorApprovalStatus,
    VendorDocument,
    VendorHours,
)
from core_api.modules.catalog.domain.ports import (
    ProductRepository,
    VendorDocumentRepository,
    VendorRepository,
)
from zippo_shared.application.events import DomainEvent
from zippo_shared.application.ports import Clock, EventPublisher, IdGenerator
from zippo_shared.domain.exceptions import ConflictError, ForbiddenError, NotFoundError
from zippo_shared.domain.value_objects import GeoPoint, Money


class CatalogService:
    """Application service for vendor profiles, onboarding docs, and gift products."""

    def __init__(
        self,
        *,
        vendors: VendorRepository,
        vendor_docs: VendorDocumentRepository,
        products: ProductRepository,
        clock: Clock,
        ids: IdGenerator,
        events: EventPublisher,
    ) -> None:
        self._vendors = vendors
        self._vendor_docs = vendor_docs
        self._products = products
        self._clock = clock
        self._ids = ids
        self._events = events

    async def register_vendor(
        self,
        *,
        owner_user_id: UUID,
        shop_name: str,
        description: str,
        area: str,
        address_line: str,
        lat: float,
        lng: float,
        hourly_capacity: int = 6,
        is_local: bool = True,
    ) -> Vendor:
        if await self._vendors.get_by_owner(owner_user_id) is not None:
            raise ConflictError("User already manages a vendor profile")
        default_hours = [
            VendorHours(weekday=d, open_time=time(8, 0), close_time=time(20, 0)) for d in range(7)
        ]
        vendor = Vendor(
            id=self._ids.next_id(),
            owner_user_id=owner_user_id,
            shop_name=shop_name.strip(),
            description=description.strip(),
            area=area.strip(),
            address_line=address_line.strip(),
            point=GeoPoint(lat=lat, lng=lng),
            hourly_capacity=hourly_capacity,
            is_local=is_local,
            hours=default_hours,
        )
        await self._vendors.save(vendor)
        await self._events.publish(
            DomainEvent(
                event_type="catalog.vendor_registered",
                aggregate_id=vendor.id,
                payload={"shop_name": vendor.shop_name, "area": vendor.area},
            )
        )
        return vendor

    async def submit_vendor_document(
        self,
        *,
        owner_user_id: UUID,
        doc_type: str,
        file_url: str,
    ) -> VendorDocument:
        vendor = await self._require_vendor_by_owner(owner_user_id)
        doc = VendorDocument(
            id=self._ids.next_id(),
            vendor_id=vendor.id,
            doc_type=doc_type.strip(),
            file_url=file_url.strip(),
            status=VendorApprovalStatus.PENDING_REVIEW,
        )
        await self._vendor_docs.save(doc)
        return doc

    async def get_vendor(self, vendor_id: UUID) -> Vendor:
        vendor = await self._vendors.get_by_id(vendor_id)
        if vendor is None:
            raise NotFoundError("Vendor not found")
        return vendor

    async def create_product(
        self,
        *,
        owner_user_id: UUID,
        category_name: str,
        name: str,
        description: str,
        price_centavos: int,
        lead_time_minutes: int,
        stock_qty: int,
        tier: ProductTier = ProductTier.STANDARD,
        is_food: bool = False,
        allergen_info: str = "",
        occasion_tags: list[str] | None = None,
        recipient_tags: list[str] | None = None,
        style_tags: list[str] | None = None,
        image_url: str | None = None,
    ) -> Product:
        vendor = await self._require_vendor_by_owner(owner_user_id)
        product = Product(
            id=self._ids.next_id(),
            vendor_id=vendor.id,
            category_name=category_name.strip(),
            name=name.strip(),
            description=description.strip(),
            price=Money(centavos=price_centavos),
            lead_time_minutes=lead_time_minutes,
            stock_qty=stock_qty,
            tier=tier,
            is_food=is_food,
            allergen_info=allergen_info.strip(),
            occasion_tags=occasion_tags or [],
            recipient_tags=recipient_tags or [],
            style_tags=style_tags or [],
            image_url=image_url,
            created_at=self._clock.now(),
        )
        await self._products.save(product)
        return product

    async def update_product(
        self,
        *,
        owner_user_id: UUID,
        product_id: UUID,
        category_name: str | None = None,
        name: str | None = None,
        description: str | None = None,
        price_centavos: int | None = None,
        stock_qty: int | None = None,
        is_active: bool | None = None,
        lead_time_minutes: int | None = None,
        tier: ProductTier | None = None,
        is_food: bool | None = None,
        allergen_info: str | None = None,
        occasion_tags: list[str] | None = None,
        recipient_tags: list[str] | None = None,
        style_tags: list[str] | None = None,
        image_url: str | None = None,
    ) -> Product:
        vendor = await self._require_vendor_by_owner(owner_user_id)
        product = await self._products.get_by_id(product_id)
        if product is None or product.vendor_id != vendor.id:
            raise NotFoundError("Product not found for this vendor")

        updated = Product(
            id=product.id,
            vendor_id=product.vendor_id,
            category_name=(
                category_name.strip() if category_name is not None else product.category_name
            ),
            name=name.strip() if name is not None else product.name,
            description=description.strip() if description is not None else product.description,
            price=Money(centavos=price_centavos) if price_centavos is not None else product.price,
            lead_time_minutes=(
                lead_time_minutes if lead_time_minutes is not None else product.lead_time_minutes
            ),
            stock_qty=stock_qty if stock_qty is not None else product.stock_qty,
            tier=tier if tier is not None else product.tier,
            is_food=is_food if is_food is not None else product.is_food,
            allergen_info=(
                allergen_info.strip() if allergen_info is not None else product.allergen_info
            ),
            occasion_tags=occasion_tags if occasion_tags is not None else product.occasion_tags,
            recipient_tags=recipient_tags if recipient_tags is not None else product.recipient_tags,
            style_tags=style_tags if style_tags is not None else product.style_tags,
            image_url=image_url if image_url is not None else product.image_url,
            is_active=is_active if is_active is not None else product.is_active,
            impression_count=product.impression_count,
            created_at=product.created_at,
        )
        await self._products.save(updated)
        return updated

    async def import_products_csv(
        self,
        *,
        owner_user_id: UUID,
        csv_text: str,
    ) -> CsvImportResult:
        vendor = await self._require_vendor_by_owner(owner_user_id)
        result = parse_products_csv(csv_text=csv_text, vendor_id=vendor.id, ids=self._ids)
        for product in result.products:
            product.created_at = self._clock.now()
            await self._products.save(product)
        return result

    async def get_product(self, product_id: UUID) -> Product:
        product = await self._products.get_by_id(product_id)
        if product is None:
            raise NotFoundError("Product not found")
        return product

    async def list_vendor_products(self, *, owner_user_id: UUID) -> list[Product]:
        vendor = await self._require_vendor_by_owner(owner_user_id)
        return await self._products.list_by_vendor(vendor.id)

    async def _require_vendor_by_owner(self, owner_user_id: UUID) -> Vendor:
        vendor = await self._vendors.get_by_owner(owner_user_id)
        if vendor is None:
            raise ForbiddenError("No vendor profile registered for this user")
        return vendor

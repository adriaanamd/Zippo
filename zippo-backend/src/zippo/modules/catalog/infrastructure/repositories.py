"""SQLAlchemy repository adapters for vendors and products."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from zippo.modules.catalog.domain.models import (
    Product,
    ProductTier,
    Vendor,
    VendorApprovalStatus,
    VendorDocument,
    VendorHours,
)
from zippo.modules.catalog.infrastructure.models import (
    ProductORM,
    VendorDocumentORM,
    VendorHoursORM,
    VendorORM,
)
from zippo.shared.domain.value_objects import GeoPoint, Money, uuid7


class SqlAlchemyVendorRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, vendor_id: UUID) -> Vendor | None:
        row = await self._session.get(VendorORM, vendor_id)
        return self._to_domain(row) if row else None

    async def get_by_owner(self, owner_user_id: UUID) -> Vendor | None:
        stmt = select(VendorORM).where(VendorORM.owner_user_id == owner_user_id)
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return self._to_domain(row) if row else None

    async def list_all(self) -> list[Vendor]:
        rows = (await self._session.execute(select(VendorORM))).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def save(self, vendor: Vendor) -> None:
        row = await self._session.get(VendorORM, vendor.id)
        now = datetime.now(UTC)
        if row is None:
            row = VendorORM(
                id=vendor.id,
                owner_user_id=vendor.owner_user_id,
                shop_name=vendor.shop_name,
                description=vendor.description,
                logo_url=vendor.logo_url,
                area=vendor.area,
                address_line=vendor.address_line,
                lat=vendor.point.lat,
                lng=vendor.point.lng,
                hourly_capacity=vendor.hourly_capacity,
                is_local=vendor.is_local,
                approval_status=vendor.approval_status.value,
                reliability_score=vendor.reliability_score,
                created_at=now,
                hours=[
                    VendorHoursORM(
                        id=uuid7(),
                        vendor_id=vendor.id,
                        weekday=h.weekday,
                        open_time=h.open_time,
                        close_time=h.close_time,
                        is_closed=h.is_closed,
                    )
                    for h in vendor.hours
                ],
            )
            self._session.add(row)
        else:
            row.shop_name = vendor.shop_name
            row.description = vendor.description
            row.logo_url = vendor.logo_url
            row.area = vendor.area
            row.address_line = vendor.address_line
            row.lat = vendor.point.lat
            row.lng = vendor.point.lng
            row.hourly_capacity = vendor.hourly_capacity
            row.is_local = vendor.is_local
            row.approval_status = vendor.approval_status.value
            row.reliability_score = vendor.reliability_score
        await self._session.flush()

    @staticmethod
    def _to_domain(row: VendorORM) -> Vendor:
        return Vendor(
            id=row.id,
            owner_user_id=row.owner_user_id,
            shop_name=row.shop_name,
            description=row.description,
            logo_url=row.logo_url,
            area=row.area,
            address_line=row.address_line,
            point=GeoPoint(lat=row.lat, lng=row.lng),
            hourly_capacity=row.hourly_capacity,
            is_local=row.is_local,
            approval_status=VendorApprovalStatus(row.approval_status),
            reliability_score=row.reliability_score,
            hours=[
                VendorHours(
                    weekday=h.weekday,
                    open_time=h.open_time,
                    close_time=h.close_time,
                    is_closed=h.is_closed,
                )
                for h in row.hours
            ],
        )


class SqlAlchemyVendorDocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_vendor(self, vendor_id: UUID) -> list[VendorDocument]:
        stmt = select(VendorDocumentORM).where(VendorDocumentORM.vendor_id == vendor_id)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            VendorDocument(
                id=r.id,
                vendor_id=r.vendor_id,
                doc_type=r.doc_type,
                file_url=r.file_url,
                status=VendorApprovalStatus(r.status),
            )
            for r in rows
        ]

    async def save(self, doc: VendorDocument) -> None:
        row = await self._session.get(VendorDocumentORM, doc.id)
        if row is None:
            row = VendorDocumentORM(
                id=doc.id,
                vendor_id=doc.vendor_id,
                doc_type=doc.doc_type,
                file_url=doc.file_url,
                status=doc.status.value,
            )
            self._session.add(row)
        else:
            row.status = doc.status.value
        await self._session.flush()


class SqlAlchemyProductRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, product_id: UUID) -> Product | None:
        row = await self._session.get(ProductORM, product_id)
        return self._to_domain(row) if row else None

    async def list_by_vendor(self, vendor_id: UUID) -> list[Product]:
        stmt = select(ProductORM).where(ProductORM.vendor_id == vendor_id)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def list_active_within_budget(self, *, budget_max_centavos: int) -> list[Product]:
        # SQL-first hard budget constraint per PRD 7.4 M1
        stmt = select(ProductORM).where(
            ProductORM.is_active.is_(True),
            ProductORM.stock_qty > 0,
            ProductORM.price_centavos <= budget_max_centavos,
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def save(self, product: Product) -> None:
        row = await self._session.get(ProductORM, product.id)
        now = datetime.now(UTC)
        if row is None:
            row = ProductORM(
                id=product.id,
                vendor_id=product.vendor_id,
                category_name=product.category_name,
                name=product.name,
                description=product.description,
                image_url=product.image_url,
                price_centavos=product.price.centavos,
                lead_time_minutes=product.lead_time_minutes,
                stock_qty=product.stock_qty,
                tier=product.tier.value,
                is_food=product.is_food,
                allergen_info=product.allergen_info,
                occasion_tags=product.occasion_tags,
                recipient_tags=product.recipient_tags,
                style_tags=product.style_tags,
                is_active=product.is_active,
                impression_count=product.impression_count,
                created_at=product.created_at or now,
            )
            self._session.add(row)
        else:
            row.category_name = product.category_name
            row.name = product.name
            row.description = product.description
            row.image_url = product.image_url
            row.price_centavos = product.price.centavos
            row.lead_time_minutes = product.lead_time_minutes
            row.stock_qty = product.stock_qty
            row.tier = product.tier.value
            row.is_food = product.is_food
            row.allergen_info = product.allergen_info
            row.occasion_tags = product.occasion_tags
            row.recipient_tags = product.recipient_tags
            row.style_tags = product.style_tags
            row.is_active = product.is_active
            row.impression_count = product.impression_count
        await self._session.flush()

    async def increment_impressions(self, product_ids: list[UUID]) -> None:
        if not product_ids:
            return
        stmt = (
            update(ProductORM)
            .where(ProductORM.id.in_(product_ids))
            .values(impression_count=ProductORM.impression_count + 1)
        )
        await self._session.execute(stmt)

    @staticmethod
    def _to_domain(row: ProductORM) -> Product:
        created_at = row.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=UTC)
        return Product(
            id=row.id,
            vendor_id=row.vendor_id,
            category_name=row.category_name,
            name=row.name,
            description=row.description,
            image_url=row.image_url,
            price=Money(centavos=row.price_centavos),
            lead_time_minutes=row.lead_time_minutes,
            stock_qty=row.stock_qty,
            tier=ProductTier(row.tier),
            is_food=row.is_food,
            allergen_info=row.allergen_info,
            occasion_tags=list(row.occasion_tags or []),
            recipient_tags=list(row.recipient_tags or []),
            style_tags=list(row.style_tags or []),
            is_active=row.is_active,
            impression_count=row.impression_count,
            created_at=created_at,
        )

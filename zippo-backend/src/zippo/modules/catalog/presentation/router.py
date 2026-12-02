"""FastAPI inbound HTTP adapter for buyer catalog & vendor portal endpoints."""

from __future__ import annotations

from datetime import time
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from zippo.modules.catalog.application.use_cases import CatalogService
from zippo.modules.catalog.domain.models import (
    Product,
    ProductTier,
    Vendor,
    VendorHours,
    VendorMember,
)
from zippo.modules.catalog.infrastructure.repositories import (
    SqlAlchemyProductRepository,
    SqlAlchemyVendorDocumentRepository,
    SqlAlchemyVendorMemberRepository,
    SqlAlchemyVendorRepository,
)
from zippo.modules.identity.domain.models import UserRole
from zippo.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from zippo.modules.identity.presentation.dependencies import (
    AuthPrincipal,
    get_db_session,
    get_event_bus,
    require_roles,
)
from zippo.shared.domain.exceptions import ConflictError, NotFoundError
from zippo.shared.domain.value_objects import GeoPoint, uuid7
from zippo.shared.infrastructure.system_clock import SystemClock, Uuid7Generator
from zippo.shared.infrastructure.uploads import (
    DOCUMENT_TYPES,
    PROOF_IMAGE_TYPES,
    resolve_uploaded_file,
    save_uploaded_file,
)

router = APIRouter(prefix="/v1", tags=["catalog"])


def get_catalog_service(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> CatalogService:
    return CatalogService(
        vendors=SqlAlchemyVendorRepository(session),
        vendor_docs=SqlAlchemyVendorDocumentRepository(session),
        products=SqlAlchemyProductRepository(session),
        clock=SystemClock(),
        ids=Uuid7Generator(),
        events=get_event_bus(request),
    )


class VendorCreateRequest(BaseModel):
    shop_name: str = Field(min_length=2, max_length=255)
    description: str = ""
    area: str
    address_line: str
    lat: float
    lng: float
    hourly_capacity: int = Field(default=6, gt=0)
    is_local: bool = True


class VendorUpdateRequest(BaseModel):
    shop_name: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = None
    area: str | None = None
    address_line: str | None = None
    lat: float | None = None
    lng: float | None = None
    hourly_capacity: int | None = Field(default=None, gt=0)
    is_open: bool | None = None
    logo_url: str | None = None
    payout_method: str | None = None
    payout_account_name: str | None = None
    payout_account_number: str | None = None
    payout_cadence: str | None = None


class VendorHoursDTO(BaseModel):
    weekday: int = Field(ge=0, le=6)
    open_time: str = "08:00"
    close_time: str = "20:00"
    is_closed: bool = False


class VendorHoursUpdateRequest(BaseModel):
    hours: list[VendorHoursDTO]


class VendorResponse(BaseModel):
    id: UUID
    shop_name: str
    description: str
    area: str
    address_line: str
    lat: float
    lng: float
    hourly_capacity: int
    is_local: bool
    is_open: bool = True
    logo_url: str | None = None
    approval_status: str
    reliability_score: float
    payout_method: str = ""
    payout_account_name: str = ""
    payout_account_number: str = ""
    payout_cadence: str = "weekly"
    hours: list[VendorHoursDTO] = []


class VendorDocumentRequest(BaseModel):
    doc_type: str
    file_url: str


class ProductCreateRequest(BaseModel):
    category_name: str
    name: str
    description: str = ""
    price_centavos: int = Field(gt=0)
    lead_time_minutes: int = Field(ge=0)
    stock_qty: int = Field(ge=0)
    tier: ProductTier = ProductTier.STANDARD
    is_food: bool = False
    allergen_info: str = ""
    occasion_tags: list[str] = []
    recipient_tags: list[str] = []
    style_tags: list[str] = []
    image_url: str | None = None


class ProductUpdateRequest(BaseModel):
    category_name: str | None = None
    name: str | None = None
    description: str | None = None
    price_centavos: int | None = Field(default=None, gt=0)
    stock_qty: int | None = Field(default=None, ge=0)
    is_active: bool | None = None
    lead_time_minutes: int | None = Field(default=None, ge=0)
    tier: ProductTier | None = None
    is_food: bool | None = None
    allergen_info: str | None = None
    occasion_tags: list[str] | None = None
    recipient_tags: list[str] | None = None
    style_tags: list[str] | None = None
    image_url: str | None = None


class ProductResponse(BaseModel):
    id: UUID
    vendor_id: UUID
    shop_name: str = ""
    vendor_lat: float | None = None
    vendor_lng: float | None = None
    category_name: str
    name: str
    description: str
    price_centavos: int
    price_php: float
    lead_time_minutes: int
    stock_qty: int
    tier: ProductTier
    is_food: bool
    allergen_info: str
    occasion_tags: list[str]
    recipient_tags: list[str]
    style_tags: list[str]
    image_url: str | None
    is_active: bool


class CsvImportRequest(BaseModel):
    csv_text: str


class StaffInviteRequest(BaseModel):
    email: str


class StaffMemberResponse(BaseModel):
    user_id: UUID
    email: str
    full_name: str
    role: str


def _vendor_to_resp(v: Vendor) -> VendorResponse:
    return VendorResponse(
        id=v.id,
        shop_name=v.shop_name,
        description=v.description,
        area=v.area,
        address_line=v.address_line,
        lat=v.point.lat,
        lng=v.point.lng,
        hourly_capacity=v.hourly_capacity,
        is_local=v.is_local,
        is_open=v.is_open,
        logo_url=v.logo_url,
        approval_status=v.approval_status.value,
        reliability_score=v.reliability_score,
        payout_method=v.payout_method,
        payout_account_name=v.payout_account_name,
        payout_account_number=v.payout_account_number,
        payout_cadence=v.payout_cadence,
        hours=[
            VendorHoursDTO(
                weekday=h.weekday,
                open_time=h.open_time.strftime("%H:%M"),
                close_time=h.close_time.strftime("%H:%M"),
                is_closed=h.is_closed,
            )
            for h in sorted(v.hours, key=lambda item: item.weekday)
        ],
    )


def _product_to_resp(p: Product, vendor: Vendor | None = None) -> ProductResponse:
    return ProductResponse(
        id=p.id,
        vendor_id=p.vendor_id,
        shop_name=vendor.shop_name if vendor else "",
        vendor_lat=vendor.point.lat if vendor else None,
        vendor_lng=vendor.point.lng if vendor else None,
        category_name=p.category_name,
        name=p.name,
        description=p.description,
        price_centavos=p.price.centavos,
        price_php=p.price.pesos,
        lead_time_minutes=p.lead_time_minutes,
        stock_qty=p.stock_qty,
        tier=p.tier,
        is_food=p.is_food,
        allergen_info=p.allergen_info,
        occasion_tags=p.occasion_tags,
        recipient_tags=p.recipient_tags,
        style_tags=p.style_tags,
        image_url=p.image_url,
        is_active=p.is_active,
    )


@router.get("/catalog/summary")
async def get_catalog_summary(
    service: CatalogService = Depends(get_catalog_service),
) -> dict[str, object]:
    vendors = await service._vendors.list_all()
    approved = [v for v in vendors if v.approval_status.value == "approved"]
    products = await service._products.list_active_within_budget(budget_max_centavos=10_000_000)
    areas = sorted({v.area for v in approved if v.area.strip()})
    categories = sorted({p.category_name for p in products if p.category_name.strip()})
    return {
        "vendor_count": len(approved),
        "product_count": len(products),
        "areas": areas,
        "categories": categories,
    }


@router.get("/products", response_model=list[ProductResponse])
async def list_public_products(
    category: str | None = None,
    vendor_id: UUID | None = None,
    budget_max_centavos: int = 10_000_000,
    service: CatalogService = Depends(get_catalog_service),
) -> list[ProductResponse]:
    products = await service._products.list_active_within_budget(
        budget_max_centavos=budget_max_centavos
    )
    vendors = {v.id: v for v in await service._vendors.list_all()}
    cat_norm = category.strip().lower() if category and category != "All" else None
    filtered = [
        p
        for p in products
        if (not cat_norm or p.category_name.strip().lower() == cat_norm)
        and (vendor_id is None or p.vendor_id == vendor_id)
    ]
    return [_product_to_resp(p, vendors.get(p.vendor_id)) for p in filtered]


@router.get("/vendors/{vendor_id}", response_model=VendorResponse)
async def get_vendor(
    vendor_id: UUID,
    service: CatalogService = Depends(get_catalog_service),
) -> VendorResponse:
    return _vendor_to_resp(await service.get_vendor(vendor_id))


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: UUID,
    service: CatalogService = Depends(get_catalog_service),
) -> ProductResponse:
    product = await service.get_product(product_id)
    vendor = await service._vendors.get_by_id(product.vendor_id)
    return _product_to_resp(product, vendor)


@router.get("/vendor/profile", response_model=VendorResponse)
async def get_my_vendor_profile(
    principal: AuthPrincipal = Depends(
        require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF, UserRole.OPS_ADMIN)
    ),
    service: CatalogService = Depends(get_catalog_service),
) -> VendorResponse:
    vendor = await service._require_vendor_by_owner(principal.user_id)
    return _vendor_to_resp(vendor)


@router.post("/vendor/profile", response_model=VendorResponse, status_code=201)
async def register_vendor_profile(
    payload: VendorCreateRequest,
    principal: AuthPrincipal = Depends(
        require_roles(UserRole.VENDOR_OWNER, UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)
    ),
    service: CatalogService = Depends(get_catalog_service),
) -> VendorResponse:
    vendor = await service.register_vendor(
        owner_user_id=principal.user_id,
        shop_name=payload.shop_name,
        description=payload.description,
        area=payload.area,
        address_line=payload.address_line,
        lat=payload.lat,
        lng=payload.lng,
        hourly_capacity=payload.hourly_capacity,
        is_local=payload.is_local,
    )
    return _vendor_to_resp(vendor)


@router.patch("/vendor/profile", response_model=VendorResponse)
async def update_my_vendor_profile(
    payload: VendorUpdateRequest,
    principal: AuthPrincipal = Depends(
        require_roles(
            UserRole.VENDOR_OWNER,
            UserRole.VENDOR_STAFF,
            UserRole.OPS_ADMIN,
            UserRole.SUPER_ADMIN,
        )
    ),
    service: CatalogService = Depends(get_catalog_service),
) -> VendorResponse:
    vendor = await service._require_vendor_by_owner(principal.user_id)
    if payload.shop_name is not None:
        vendor.shop_name = payload.shop_name.strip()
    if payload.description is not None:
        vendor.description = payload.description.strip()
    if payload.area is not None:
        vendor.area = payload.area.strip()
    if payload.address_line is not None:
        vendor.address_line = payload.address_line.strip()
    if payload.lat is not None and payload.lng is not None:
        vendor.point = GeoPoint(lat=payload.lat, lng=payload.lng)
    if payload.hourly_capacity is not None:
        vendor.hourly_capacity = payload.hourly_capacity
    if payload.is_open is not None:
        vendor.is_open = payload.is_open
    if payload.logo_url is not None:
        vendor.logo_url = payload.logo_url.strip() or None
    if payload.payout_method is not None:
        vendor.payout_method = payload.payout_method.strip()
    if payload.payout_account_name is not None:
        vendor.payout_account_name = payload.payout_account_name.strip()
    if payload.payout_account_number is not None:
        vendor.payout_account_number = payload.payout_account_number.strip()
    if payload.payout_cadence is not None and payload.payout_cadence in {"weekly", "twice_weekly"}:
        vendor.payout_cadence = payload.payout_cadence
    await service._vendors.save(vendor)
    return _vendor_to_resp(vendor)


@router.post("/vendor/logo/upload", response_model=VendorResponse)
async def upload_vendor_logo(
    request: Request,
    file: UploadFile = File(...),
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    service: CatalogService = Depends(get_catalog_service),
) -> VendorResponse:
    vendor = await service._require_vendor_by_owner(principal.user_id)
    logo_url = await save_uploaded_file(
        uploads_dir=request.app.state.settings.uploads_dir,
        bucket="vendor-logos",
        prefix=str(vendor.id),
        file=file,
        allowed_types=PROOF_IMAGE_TYPES,
    )
    vendor.logo_url = logo_url
    await service._vendors.save(vendor)
    return _vendor_to_resp(vendor)


@router.get("/uploads/vendor-logos/{filename}")
async def get_vendor_logo_file(filename: str, request: Request) -> FileResponse:
    path, media_type = resolve_uploaded_file(
        uploads_dir=request.app.state.settings.uploads_dir,
        bucket="vendor-logos",
        filename=filename,
    )
    return FileResponse(path, media_type=media_type)


@router.get("/vendor/hours", response_model=list[VendorHoursDTO])
async def get_vendor_hours(
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    service: CatalogService = Depends(get_catalog_service),
) -> list[VendorHoursDTO]:
    vendor = await service._require_vendor_by_owner(principal.user_id)
    return [
        VendorHoursDTO(
            weekday=h.weekday,
            open_time=h.open_time.strftime("%H:%M"),
            close_time=h.close_time.strftime("%H:%M"),
            is_closed=h.is_closed,
        )
        for h in sorted(vendor.hours, key=lambda item: item.weekday)
    ]


@router.put("/vendor/hours", response_model=list[VendorHoursDTO])
async def update_vendor_hours(
    payload: VendorHoursUpdateRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    service: CatalogService = Depends(get_catalog_service),
) -> list[VendorHoursDTO]:
    vendor = await service._require_vendor_by_owner(principal.user_id)
    parsed: list[VendorHours] = []
    for item in payload.hours:
        open_h, open_m = (int(x) for x in item.open_time.split(":")[:2])
        close_h, close_m = (int(x) for x in item.close_time.split(":")[:2])
        parsed.append(
            VendorHours(
                weekday=item.weekday,
                open_time=time(open_h, open_m),
                close_time=time(close_h, close_m),
                is_closed=item.is_closed,
            )
        )
    vendor.hours = parsed
    await service._vendors.save(vendor)
    return [
        VendorHoursDTO(
            weekday=h.weekday,
            open_time=h.open_time.strftime("%H:%M"),
            close_time=h.close_time.strftime("%H:%M"),
            is_closed=h.is_closed,
        )
        for h in sorted(vendor.hours, key=lambda item: item.weekday)
    ]


@router.get("/vendor/documents")
async def list_vendor_documents(
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    service: CatalogService = Depends(get_catalog_service),
) -> list[dict[str, str]]:
    vendor = await service._require_vendor_by_owner(principal.user_id)
    docs = await service._vendor_docs.list_by_vendor(vendor.id)
    return [
        {
            "id": str(d.id),
            "doc_type": d.doc_type,
            "file_url": d.file_url,
            "status": d.status.value,
        }
        for d in docs
    ]


@router.post("/vendor/documents", status_code=201)
async def submit_vendor_document(
    payload: VendorDocumentRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER)),
    service: CatalogService = Depends(get_catalog_service),
) -> dict[str, str]:
    doc = await service.submit_vendor_document(
        owner_user_id=principal.user_id,
        doc_type=payload.doc_type,
        file_url=payload.file_url,
    )
    return {
        "id": str(doc.id),
        "doc_type": doc.doc_type,
        "file_url": doc.file_url,
        "status": doc.status.value,
    }


@router.post("/vendor/documents/upload", status_code=201)
async def upload_vendor_document(
    request: Request,
    doc_type: str = Form(...),
    file: UploadFile = File(...),
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER)),
    service: CatalogService = Depends(get_catalog_service),
) -> dict[str, str]:
    vendor = await service._require_vendor_by_owner(principal.user_id)
    file_url = await save_uploaded_file(
        uploads_dir=request.app.state.settings.uploads_dir,
        bucket="vendor-docs",
        prefix=str(vendor.id),
        file=file,
        allowed_types=DOCUMENT_TYPES,
    )
    doc = await service.submit_vendor_document(
        owner_user_id=principal.user_id,
        doc_type=doc_type,
        file_url=file_url,
    )
    return {
        "id": str(doc.id),
        "doc_type": doc.doc_type,
        "file_url": doc.file_url,
        "status": doc.status.value,
    }


@router.get("/uploads/vendor-docs/{filename}")
async def get_vendor_document_file(
    filename: str,
    request: Request,
) -> FileResponse:
    path, media_type = resolve_uploaded_file(
        uploads_dir=request.app.state.settings.uploads_dir,
        bucket="vendor-docs",
        filename=filename,
    )
    return FileResponse(path, media_type=media_type)


@router.get("/vendor/products", response_model=list[ProductResponse])
async def list_vendor_products(
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    service: CatalogService = Depends(get_catalog_service),
) -> list[ProductResponse]:
    vendor = await service._require_vendor_by_owner(principal.user_id)
    items = await service._products.list_by_vendor(vendor.id)
    return [_product_to_resp(p, vendor) for p in items]


@router.post("/vendor/products", response_model=ProductResponse, status_code=201)
async def create_vendor_product(
    payload: ProductCreateRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    service: CatalogService = Depends(get_catalog_service),
) -> ProductResponse:
    product = await service.create_product(
        owner_user_id=principal.user_id,
        category_name=payload.category_name,
        name=payload.name,
        description=payload.description,
        price_centavos=payload.price_centavos,
        lead_time_minutes=payload.lead_time_minutes,
        stock_qty=payload.stock_qty,
        tier=payload.tier,
        is_food=payload.is_food,
        allergen_info=payload.allergen_info,
        occasion_tags=payload.occasion_tags,
        recipient_tags=payload.recipient_tags,
        style_tags=payload.style_tags,
        image_url=payload.image_url,
    )
    return _product_to_resp(product)


@router.patch("/vendor/products/{product_id}", response_model=ProductResponse)
async def update_vendor_product(
    product_id: UUID,
    payload: ProductUpdateRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    service: CatalogService = Depends(get_catalog_service),
) -> ProductResponse:
    product = await service.update_product(
        owner_user_id=principal.user_id,
        product_id=product_id,
        category_name=payload.category_name,
        name=payload.name,
        description=payload.description,
        price_centavos=payload.price_centavos,
        stock_qty=payload.stock_qty,
        is_active=payload.is_active,
        lead_time_minutes=payload.lead_time_minutes,
        tier=payload.tier,
        is_food=payload.is_food,
        allergen_info=payload.allergen_info,
        occasion_tags=payload.occasion_tags,
        recipient_tags=payload.recipient_tags,
        style_tags=payload.style_tags,
        image_url=payload.image_url,
    )
    return _product_to_resp(product)


@router.post("/vendor/products/image-upload", status_code=201)
async def upload_product_image(
    request: Request,
    file: UploadFile = File(...),
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    service: CatalogService = Depends(get_catalog_service),
) -> dict[str, str]:
    vendor = await service._require_vendor_by_owner(principal.user_id)
    image_url = await save_uploaded_file(
        uploads_dir=request.app.state.settings.uploads_dir,
        bucket="product-images",
        prefix=str(vendor.id),
        file=file,
        allowed_types=PROOF_IMAGE_TYPES,
    )
    return {"image_url": image_url}


@router.get("/uploads/product-images/{filename}")
async def get_product_image_file(filename: str, request: Request) -> FileResponse:
    path, media_type = resolve_uploaded_file(
        uploads_dir=request.app.state.settings.uploads_dir,
        bucket="product-images",
        filename=filename,
    )
    return FileResponse(path, media_type=media_type)


@router.post("/vendor/products/import", status_code=201)
async def import_vendor_products_csv(
    payload: CsvImportRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER)),
    service: CatalogService = Depends(get_catalog_service),
) -> dict[str, int]:
    res = await service.import_products_csv(
        owner_user_id=principal.user_id,
        csv_text=payload.csv_text,
    )
    return {"imported_count": res.imported_count}


@router.get("/vendor/staff", response_model=list[StaffMemberResponse])
async def list_vendor_staff(
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    session: AsyncSession = Depends(get_db_session),
    service: CatalogService = Depends(get_catalog_service),
) -> list[StaffMemberResponse]:
    vendor = await service._require_vendor_by_owner(principal.user_id)
    members = await SqlAlchemyVendorMemberRepository(session).list_by_vendor(vendor.id)
    user_repo = SqlAlchemyUserRepository(session)
    out: list[StaffMemberResponse] = []
    for m in members:
        u = await user_repo.get_by_id(m.user_id)
        if u is not None:
            out.append(
                StaffMemberResponse(
                    user_id=u.id,
                    email=u.email,
                    full_name=u.full_name,
                    role=m.role,
                )
            )
    return out


@router.post("/vendor/staff", response_model=StaffMemberResponse, status_code=201)
async def add_vendor_staff(
    payload: StaffInviteRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER)),
    session: AsyncSession = Depends(get_db_session),
    service: CatalogService = Depends(get_catalog_service),
) -> StaffMemberResponse:
    vendor = await service._require_vendor_by_owner(principal.user_id)
    user_repo = SqlAlchemyUserRepository(session)
    target = await user_repo.get_by_email(payload.email.strip().lower())
    if target is None:
        raise NotFoundError("No ZIPPO account found with that email")
    if target.id == vendor.owner_user_id:
        raise ConflictError("Shop owner already has full access")
    if UserRole.VENDOR_STAFF not in target.roles:
        target.roles = {*target.roles, UserRole.VENDOR_STAFF}
        await user_repo.save(target)
    await SqlAlchemyVendorMemberRepository(session).save(
        VendorMember(
            id=uuid7(),
            vendor_id=vendor.id,
            user_id=target.id,
            role=UserRole.VENDOR_STAFF.value,
        )
    )
    return StaffMemberResponse(
        user_id=target.id,
        email=target.email,
        full_name=target.full_name,
        role=UserRole.VENDOR_STAFF.value,
    )


@router.delete("/vendor/staff/{user_id}", status_code=204)
async def remove_vendor_staff(
    user_id: UUID,
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER)),
    session: AsyncSession = Depends(get_db_session),
    service: CatalogService = Depends(get_catalog_service),
) -> None:
    vendor = await service._require_vendor_by_owner(principal.user_id)
    removed = await SqlAlchemyVendorMemberRepository(session).remove(vendor.id, user_id)
    if not removed:
        raise NotFoundError("Staff member not found for this shop")


@router.get("/vendor/analytics")
async def get_vendor_analytics(
    principal: AuthPrincipal = Depends(require_roles(UserRole.VENDOR_OWNER, UserRole.VENDOR_STAFF)),
    session: AsyncSession = Depends(get_db_session),
    service: CatalogService = Depends(get_catalog_service),
) -> dict[str, object]:
    from zippo.modules.intelligence.infrastructure.repositories import RecommendationItemORM
    from zippo.modules.orders.domain.state_machine import OrderStatus
    from zippo.modules.orders.infrastructure.models import OrderORM

    vendor = await service._require_vendor_by_owner(principal.user_id)
    products = await service._products.list_by_vendor(vendor.id)
    rec_items = (
        (
            await session.execute(
                select(RecommendationItemORM).where(RecommendationItemORM.vendor_id == vendor.id)
            )
        )
        .scalars()
        .all()
    )
    orders = (
        (await session.execute(select(OrderORM).where(OrderORM.vendor_id == vendor.id)))
        .scalars()
        .all()
    )

    rec_by_prod: dict[UUID, int] = {}
    clicks_by_prod: dict[UUID, int] = {}
    for item in rec_items:
        rec_by_prod[item.product_id] = rec_by_prod.get(item.product_id, 0) + 1
        if item.clicked:
            clicks_by_prod[item.product_id] = clicks_by_prod.get(item.product_id, 0) + 1

    orders_by_prod: dict[UUID, int] = {}
    revenue_by_prod: dict[UUID, int] = {}
    completed_orders = 0
    cancelled_orders = 0
    total_gmv_c = 0
    for o in orders:
        if o.status == OrderStatus.CANCELLED.value:
            cancelled_orders += 1
            continue
        orders_by_prod[o.product_id] = orders_by_prod.get(o.product_id, 0) + 1
        revenue_by_prod[o.product_id] = revenue_by_prod.get(o.product_id, 0) + o.subtotal_centavos
        total_gmv_c += o.subtotal_centavos
        if o.status in {
            OrderStatus.DELIVERED.value,
            OrderStatus.CASH_COLLECTED.value,
            OrderStatus.CASH_REMITTED.value,
        }:
            completed_orders += 1

    total_impressions = sum(p.impression_count for p in products)
    rec_appearances = len(rec_items)
    rec_clicks = sum(1 for item in rec_items if item.clicked)
    active_orders_count = sum(1 for o in orders if o.status != OrderStatus.CANCELLED.value)
    ctr = round(rec_clicks / rec_appearances, 4) if rec_appearances else 0.0
    conv_denom = rec_appearances or total_impressions
    conversion_rate = round(active_orders_count / conv_denom, 4) if conv_denom else 0.0

    return {
        "total_impressions": total_impressions,
        "recommendation_appearances": rec_appearances,
        "recommendation_clicks": rec_clicks,
        "click_through_rate": ctr,
        "total_orders": len(orders),
        "completed_orders": completed_orders,
        "cancelled_orders": cancelled_orders,
        "conversion_rate": conversion_rate,
        "total_gmv_centavos": total_gmv_c,
        "reliability_score": vendor.reliability_score,
        "products": [
            {
                "id": str(p.id),
                "name": p.name,
                "category_name": p.category_name,
                "impressions": p.impression_count,
                "rec_appearances": rec_by_prod.get(p.id, 0),
                "rec_clicks": clicks_by_prod.get(p.id, 0),
                "orders_count": orders_by_prod.get(p.id, 0),
                "revenue_centavos": revenue_by_prod.get(p.id, 0),
                "stock_qty": p.stock_qty,
            }
            for p in sorted(
                products,
                key=lambda x: (orders_by_prod.get(x.id, 0), x.impression_count),
                reverse=True,
            )
        ],
    }

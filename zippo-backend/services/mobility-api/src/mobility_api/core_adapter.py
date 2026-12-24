"""HTTP adapters in mobility-api for calling core-api (zero direct imports)."""

from __future__ import annotations

from datetime import time
from uuid import UUID

from fastapi import Request

from zippo_shared.clients import CoreHttpClient
from zippo_shared.domain.contracts import CatalogProductDTO, CatalogVendorDTO, VendorHoursDTO
from zippo_shared.domain.enums import ProductTier, VendorApprovalStatus
from zippo_shared.domain.value_objects import GeoPoint, Money


def get_core_client(request: Request) -> CoreHttpClient:
    client = getattr(request.app.state, "core_client", None)
    if client is None:
        settings = request.app.state.settings
        client = CoreHttpClient(
            base_url=settings.core_service_url or "http://core-api:8001",
            service_key=settings.internal_service_key,
            timeout_seconds=settings.internal_http_timeout_seconds,
        )
        request.app.state.core_client = client
    return client


def _parse_vendor(raw: dict[str, object]) -> CatalogVendorDTO:
    hours_raw = raw.get("hours", [])
    hours = [
        VendorHoursDTO(
            weekday=int(h["weekday"]),
            open_time=time.fromisoformat(str(h["open_time"])),
            close_time=time.fromisoformat(str(h["close_time"])),
            is_closed=bool(h.get("is_closed", False)),
        )
        for h in (hours_raw if isinstance(hours_raw, list) else [])
    ]
    return CatalogVendorDTO(
        id=UUID(str(raw["id"])),
        owner_user_id=UUID(str(raw["owner_user_id"])),
        shop_name=str(raw.get("shop_name", "")),
        description=str(raw.get("description", "")),
        area=str(raw.get("area", "")),
        address_line=str(raw.get("address_line", "")),
        point=GeoPoint(lat=float(raw["lat"]), lng=float(raw["lng"])),
        hourly_capacity=int(raw.get("hourly_capacity", 6)),
        is_local=bool(raw.get("is_local", True)),
        is_open=bool(raw.get("is_open", True)),
        approval_status=VendorApprovalStatus(str(raw.get("approval_status", "approved"))),
        reliability_score=float(raw.get("reliability_score", 1.0)),
        hours=hours,
        logo_url=str(raw["logo_url"]) if raw.get("logo_url") else None,
    )


def _parse_product(raw: dict[str, object]) -> CatalogProductDTO:
    from datetime import datetime

    created_raw = raw.get("created_at")
    return CatalogProductDTO(
        id=UUID(str(raw["id"])),
        vendor_id=UUID(str(raw["vendor_id"])),
        category_name=str(raw.get("category_name", "")),
        name=str(raw.get("name", "")),
        description=str(raw.get("description", "")),
        price=Money(centavos=int(raw["price_centavos"])),
        lead_time_minutes=int(raw.get("lead_time_minutes", 30)),
        stock_qty=int(raw.get("stock_qty", 0)),
        tier=ProductTier(str(raw.get("tier", "standard"))),
        is_food=bool(raw.get("is_food", False)),
        allergen_info=str(raw.get("allergen_info", "")),
        occasion_tags=list(raw.get("occasion_tags", []) or []),
        recipient_tags=list(raw.get("recipient_tags", []) or []),
        style_tags=list(raw.get("style_tags", []) or []),
        image_url=str(raw["image_url"]) if raw.get("image_url") else None,
        is_active=bool(raw.get("is_active", True)),
        impression_count=int(raw.get("impression_count", 0)),
        created_at=datetime.fromisoformat(str(created_raw)) if created_raw else None,
    )


class HttpVendorRepository:
    """Read-only VendorRepository adapter backed by core-api internal HTTP."""

    def __init__(self, client: CoreHttpClient) -> None:
        self._client = client

    async def list_approved(self) -> list[CatalogVendorDTO]:
        return [_parse_vendor(v) for v in await self._client.list_approved_vendors()]

    async def list_all(self) -> list[CatalogVendorDTO]:
        return await self.list_approved()


class HttpProductRepository:
    """Read-only ProductRepository adapter backed by core-api internal HTTP."""

    def __init__(self, client: CoreHttpClient) -> None:
        self._client = client

    async def list_active(self) -> list[CatalogProductDTO]:
        return [_parse_product(p) for p in await self._client.list_active_products()]

    async def list_active_within_budget(
        self, *, budget_max_centavos: int
    ) -> list[CatalogProductDTO]:
        products = await self.list_active()
        return [p for p in products if p.price.centavos <= budget_max_centavos]

    async def increment_impressions(self, product_ids: list[UUID]) -> None:
        await self._client.increment_product_impressions(product_ids)

"""API integration tests for catalog and vendor portal endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

from zippo_shared.bootstrap.app import create_app
from zippo_shared.config import Settings
from core_api.modules.catalog.presentation.router import router as catalog_router
from zippo_shared.domain.enums import UserRole
from core_api.modules.identity.infrastructure.security import Argon2PasswordHasher, JwtTokenService
from core_api.modules.identity.presentation.router import router as identity_router
from zippo_shared.infrastructure.database import Base


@pytest.mark.asyncio
async def test_vendor_and_product_api_flow() -> None:
    settings = Settings(app_env="test", database_url="sqlite+aiosqlite:///:memory:")
    app = create_app(settings, routers=[identity_router, catalog_router])

    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/v1/auth/register",
            json={
                "email": "mila@bakehouse.ph",
                "password": "Password123!",
                "full_name": "Aling Mila",
            },
        )
        assert reg.status_code == 201
        user_id = reg.json()["user"]["id"]

        # Create a vendor_owner JWT using app's token service (RBAC check)
        from uuid import UUID

        from core_api.modules.identity.domain.models import User

        jwt_svc = JwtTokenService(secret_key=settings.jwt_secret_key)
        vendor_token = jwt_svc.create_access_token(
            User(
                id=UUID(user_id),
                email="mila@bakehouse.ph",
                password_hash=Argon2PasswordHasher().hash("Password123!"),
                full_name="Aling Mila",
                roles={UserRole.VENDOR_OWNER},
            )
        )
        headers = {"Authorization": f"Bearer {vendor_token}"}

        vendor_res = await client.post(
            "/v1/vendor/profile",
            json={
                "shop_name": "Mila's Bakehouse",
                "description": "Artisanal local cakes and pastries",
                "area": "West Bajac-Bajac",
                "address_line": "12 Magsaysay Dr",
                "lat": 14.832,
                "lng": 120.281,
            },
            headers=headers,
        )
        assert vendor_res.status_code == 201
        vendor_id = vendor_res.json()["id"]

        prod_res = await client.post(
            "/v1/vendor/products",
            json={
                "category_name": "Cakes",
                "name": "Celebration Mini Cake",
                "price_centavos": 52000,
                "lead_time_minutes": 120,
                "stock_qty": 5,
                "is_food": True,
                "allergen_info": "Contains dairy, wheat, eggs",
                "occasion_tags": ["Birthday"],
            },
            headers=headers,
        )
        assert prod_res.status_code == 201
        product_id = prod_res.json()["id"]

        get_prod = await client.get(f"/v1/products/{product_id}")
        assert get_prod.status_code == 200
        assert get_prod.json()["price_php"] == 520.0
        assert get_prod.json()["shop_name"] == "Mila's Bakehouse"
        assert get_prod.json()["vendor_lat"] == 14.832
        assert get_prod.json()["vendor_lng"] == 120.281

        list_by_vendor = await client.get(f"/v1/products?vendor_id={vendor_id}")
        assert list_by_vendor.status_code == 200
        assert [p["id"] for p in list_by_vendor.json()] == [product_id]

        get_ven = await client.get(f"/v1/vendors/{vendor_id}")
        assert get_ven.status_code == 200
        assert get_ven.json()["shop_name"] == "Mila's Bakehouse"

    await app.state.engine.dispose()

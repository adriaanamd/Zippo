"""API integration tests for X-API-Key authentication, public catalog, and demo login."""

import pytest
from httpx import ASGITransport, AsyncClient

from tests.service_harness import create_microservice_test_gateway as create_full_app
from zippo_shared.config import Settings
from database.seed import seed_staging_data
from zippo_shared.infrastructure.database import Base


@pytest.mark.asyncio
async def test_api_key_enforcement_and_frontend_bootstrap_endpoints() -> None:
    settings = Settings(
        app_env="development",
        api_key="secret-frontend-key",
        require_api_key=True,
        database_url="sqlite+aiosqlite:///:memory:",
    )
    app = create_full_app(settings)

    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with app.state.session_factory() as session:
        await seed_staging_data(session)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # /health remains open without API key
        health = await client.get("/health")
        assert health.status_code == 200

        # /v1/* rejects missing or invalid API key
        missing = await client.get("/v1/products")
        assert missing.status_code == 401
        assert missing.json()["error"]["code"] == "invalid_api_key"

        wrong = await client.get("/v1/products", headers={"X-API-Key": "wrong"})
        assert wrong.status_code == 401

        # Valid X-API-Key grants access to catalog and demo login
        ok_headers = {"X-API-Key": "secret-frontend-key"}
        prods = await client.get("/v1/products", headers=ok_headers)
        assert prods.status_code == 200
        assert len(prods.json()) >= 6

        demo = await client.post(
            "/v1/auth/demo-login",
            headers=ok_headers,
            json={"role": "buyer"},
        )
        assert demo.status_code == 200
        buyer_token = demo.json()["access_token"]
        orders = await client.get(
            "/v1/orders",
            headers={**ok_headers, "Authorization": f"Bearer {buyer_token}"},
        )
        assert orders.status_code == 200

        # Admin overview with demo admin login
        admin_demo = await client.post(
            "/v1/auth/demo-login",
            headers=ok_headers,
            json={"role": "admin"},
        )
        assert admin_demo.status_code == 200
        admin_token = admin_demo.json()["access_token"]
        overview = await client.get(
            "/v1/admin/overview",
            headers={**ok_headers, "Authorization": f"Bearer {admin_token}"},
        )
        assert overview.status_code == 200
        assert len(overview.json()["vendors"]) >= 4

    await app.state.engine.dispose()

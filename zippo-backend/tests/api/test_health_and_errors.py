"""API contract tests for FastAPI app shell, health check, and error envelope."""

import pytest
from fastapi import APIRouter
from httpx import ASGITransport, AsyncClient

from zippo_shared.bootstrap.app import create_app
from zippo_shared.config import Settings
from zippo_shared.domain.exceptions import BudgetViolationError


@pytest.mark.asyncio
async def test_health_and_error_envelope() -> None:
    test_router = APIRouter()

    @test_router.get("/v1/test-error")
    async def trigger_error() -> None:
        raise BudgetViolationError("Price exceeds budget", details={"max": 50000})

    settings = Settings(app_env="test", database_url="sqlite+aiosqlite:///:memory:")
    app = create_app(settings, routers=[test_router])

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/health")
        assert res.status_code == 200
        assert res.json() == {"status": "ok", "service": "zippo-api", "database": "ok"}
        assert "X-Request-ID" in res.headers

        err = await client.get("/v1/test-error")
        assert err.status_code == 422
        payload = err.json()
        assert payload["error"]["code"] == "budget_violation"
        assert payload["error"]["details"] == {"max": 50000}
        assert payload["error"]["request_id"] == err.headers["X-Request-ID"]

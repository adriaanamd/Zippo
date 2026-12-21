"""API integration tests for identity authentication, OTP, sessions, and addresses."""

import pytest
from httpx import ASGITransport, AsyncClient

from zippo_shared.bootstrap.app import create_app
from zippo_shared.config import Settings
from core_api.modules.identity.infrastructure.repositories import LoggingSmsOtpAdapter
from core_api.modules.identity.presentation.router import router as identity_router
from zippo_shared.infrastructure.database import Base


@pytest.mark.asyncio
async def test_identity_auth_otp_and_address_flow() -> None:
    settings = Settings(app_env="test", database_url="sqlite+aiosqlite:///:memory:")
    app = create_app(settings, routers=[identity_router])
    sms_spy = LoggingSmsOtpAdapter()
    app.state.sms_adapter = sms_spy

    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/v1/auth/register",
            json={
                "email": "mika@zippo.ph",
                "password": "Password123!",
                "full_name": "Mika Santos",
            },
        )
        assert reg.status_code == 201
        access = reg.json()["access_token"]
        refresh = reg.json()["refresh_token"]
        assert "zippo_refresh_token" in reg.cookies

        headers = {"Authorization": f"Bearer {access}"}
        me = await client.get("/v1/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["phone_verified"] is False

        otp_req = await client.post(
            "/v1/me/phone/otp",
            json={"phone": "+639171232048"},
            headers=headers,
        )
        assert otp_req.status_code == 202
        code = sms_spy.last_otps["+639171232048"]

        verified = await client.post(
            "/v1/me/phone/verify",
            json={"code": code},
            headers=headers,
        )
        assert verified.status_code == 200
        assert verified.json()["phone_verified"] is True

        refreshed = await client.post("/v1/auth/refresh", json={"refresh_token": refresh})
        assert refreshed.status_code == 200
        new_access = refreshed.json()["access_token"]

        addr = await client.post(
            "/v1/me/addresses",
            json={
                "label": "Dorm",
                "barangay": "East Bajac-Bajac",
                "street_line": "42 Gordon Ave",
                "landmark": "Across bakery",
                "lat": 14.835,
                "lng": 120.283,
            },
            headers={"Authorization": f"Bearer {new_access}"},
        )
        assert addr.status_code == 201
        assert addr.json()["barangay"] == "East Bajac-Bajac"

        sessions = await client.get(
            "/v1/me/sessions",
            headers={"Authorization": f"Bearer {new_access}"},
        )
        assert sessions.status_code == 200
        assert len(sessions.json()) == 2

    await app.state.engine.dispose()

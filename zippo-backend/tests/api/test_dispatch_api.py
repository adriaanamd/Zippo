"""API integration tests for rider shift, live location, and dispatch offers."""

import pytest
from httpx import ASGITransport, AsyncClient

from zippo_shared.bootstrap.app import create_app
from zippo_shared.config import Settings
from mobility_api.modules.dispatch.domain.models import Rider, ServiceZone
from mobility_api.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyDispatchOfferRepository,
    SqlAlchemyRiderRepository,
    SqlAlchemyServiceZoneRepository,
)
from mobility_api.modules.dispatch.presentation.router import router as dispatch_router
from core_api.modules.identity.domain.models import User, UserRole
from core_api.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from core_api.modules.identity.infrastructure.security import JwtTokenService
from zippo_shared.domain.value_objects import Money, uuid7
from zippo_shared.infrastructure.database import Base


@pytest.mark.asyncio
async def test_rider_shift_location_and_offer_accept_api() -> None:
    settings = Settings(app_env="test", database_url="sqlite+aiosqlite:///:memory:")
    app = create_app(settings, routers=[dispatch_router])

    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    user_id = uuid7()
    rider_id = uuid7()
    order_id = uuid7()
    offer_id = uuid7()

    async with app.state.session_factory() as session:
        await SqlAlchemyUserRepository(session).save(
            User(
                id=user_id,
                email="bong@zippo.ph",
                password_hash="h",
                full_name="Kuya Bong",
                roles={UserRole.RIDER},
            )
        )
        rider = Rider(id=rider_id, user_id=user_id, full_name="Kuya Bong")
        rider.verify()
        await SqlAlchemyRiderRepository(session).save(rider)
        await SqlAlchemyServiceZoneRepository(session).save(
            ServiceZone(
                id=uuid7(),
                name="Central Olongapo",
                base_fee=Money.from_pesos(60),
                polygon=[(14.82, 120.27), (14.85, 120.27), (14.85, 120.30), (14.82, 120.30)],
            )
        )
        from datetime import UTC, datetime, timedelta

        from mobility_api.modules.dispatch.domain.models import DispatchOffer

        await SqlAlchemyDispatchOfferRepository(session).save(
            DispatchOffer(
                id=offer_id,
                order_id=order_id,
                rider_id=rider_id,
                expires_at=datetime.now(UTC) + timedelta(minutes=5),
            )
        )
        await session.commit()

    token = JwtTokenService(secret_key=settings.jwt_secret_key).create_access_token(
        User(
            id=user_id,
            email="bong@zippo.ph",
            password_hash="h",
            full_name="Kuya Bong",
            roles={UserRole.RIDER},
        )
    )
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        zones = await client.get("/v1/zones")
        assert zones.status_code == 200
        assert zones.json()[0]["name"] == "Central Olongapo"

        shift = await client.post("/v1/rider/shift", json={"action": "start"}, headers=headers)
        assert shift.status_code == 200
        assert shift.json()["status"] == "online"

        loc = await client.post(
            "/v1/rider/location",
            json={"lat": 14.835, "lng": 120.283},
            headers=headers,
        )
        assert loc.status_code == 202

        offers = await client.get("/v1/rider/offers", headers=headers)
        assert offers.status_code == 200
        assert len(offers.json()) == 1

        acc = await client.post(f"/v1/rider/offers/{offer_id}/accept", headers=headers)
        assert acc.status_code == 200
        assert acc.json()["order_id"] == str(order_id)

        dash = await client.get("/v1/rider/dashboard", headers=headers)
        assert dash.status_code == 200
        assert dash.json()["current_location"]["lat"] == pytest.approx(14.835)
        assert dash.json()["current_location"]["lng"] == pytest.approx(120.283)

    await app.state.engine.dispose()

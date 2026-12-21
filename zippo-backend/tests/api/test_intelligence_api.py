"""API integration tests for /v1/gift-requests and /v1/delivery/quote."""

from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient

from zippo_shared.bootstrap.app import create_app
from zippo_shared.config import Settings
from core_api.modules.catalog.domain.models import Product, Vendor
from core_api.modules.catalog.infrastructure.repositories import (
    SqlAlchemyProductRepository,
    SqlAlchemyVendorRepository,
)
from core_api.modules.identity.domain.models import User, UserRole
from core_api.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from mobility_api.modules.intelligence.domain.m3_optimizer import CandidateRider
from mobility_api.modules.intelligence.presentation.router import router as intelligence_router
from zippo_shared.domain.value_objects import GeoPoint, Money, uuid7
from zippo_shared.infrastructure.database import Base


class _FixedRiderProvider:
    def __init__(self, riders: list[CandidateRider]) -> None:
        self._riders = riders

    async def list_online_verified_riders(self) -> list[CandidateRider]:
        return self._riders


@pytest.mark.asyncio
async def test_gift_request_and_delivery_quote_endpoints() -> None:
    settings = Settings(app_env="test", database_url="sqlite+aiosqlite:///:memory:")
    app = create_app(settings, routers=[intelligence_router])
    rider_id = uuid7()
    app.state.rider_provider_factory = lambda _s: _FixedRiderProvider(
        [
            CandidateRider(
                rider_id=rider_id,
                current_point=GeoPoint(14.835, 120.283),
                active_load_units=0,
                capacity_units=4,
                recent_jobs_today=1,
            )
        ]
    )

    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with app.state.session_factory() as session:
        user_repo = SqlAlchemyUserRepository(session)
        vendor_repo = SqlAlchemyVendorRepository(session)
        prod_repo = SqlAlchemyProductRepository(session)

        for idx, (shop, cat, name, price) in enumerate(
            [
                ("Harbor Blooms", "Flowers", "Blush Garden Bouquet", 48000),
                ("Mila's Bakehouse", "Cakes", "Celebration Mini Cake", 52000),
                ("Subic Cacao Co.", "Chocolates", "Cacao Keepsake Box", 39500),
                ("Sunday Studio", "Gift Sets", "Luxury Spa Set", 95000),
            ]
        ):
            owner_id = uuid7()
            await user_repo.save(
                User(
                    id=owner_id,
                    email=f"owner{idx}@zippo.ph",
                    password_hash="h",
                    full_name=shop,
                    roles={UserRole.VENDOR_OWNER},
                )
            )
            v = Vendor(
                id=uuid7(),
                owner_user_id=owner_id,
                shop_name=shop,
                description="",
                area="East Bajac-Bajac",
                address_line="10 Rizal Ave",
                point=GeoPoint(14.835, 120.283),
            )
            v.approve()
            await vendor_repo.save(v)
            await prod_repo.save(
                Product(
                    id=uuid7(),
                    vendor_id=v.id,
                    category_name=cat,
                    name=name,
                    description="",
                    price=Money(centavos=price),
                    lead_time_minutes=30,
                    stock_qty=5,
                    occasion_tags=["Birthday"],
                    recipient_tags=["Close friend"],
                )
            )
        await session.commit()

    now = datetime.now(UTC)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.post(
            "/v1/gift-requests",
            json={
                "occasion": "Birthday",
                "relationship": "Close friend",
                "age_band": "18-24",
                "budget_max_centavos": 60000,
                "delivery_area": "East Bajac-Bajac",
                "window_start": (now + timedelta(hours=2)).isoformat(),
                "window_end": (now + timedelta(hours=3)).isoformat(),
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert len(body["top_picks"]) == 3
        assert all(item["price_centavos"] <= 60000 for item in body["top_picks"])

        quote = await client.post(
            "/v1/delivery/quote",
            json={
                "vendor_lat": 14.835,
                "vendor_lng": 120.283,
                "dropoff_lat": 14.840,
                "dropoff_lng": 120.287,
                "prep_minutes": 30,
                "window_start": (now + timedelta(hours=2)).isoformat(),
                "window_end": (now + timedelta(hours=3)).isoformat(),
            },
        )
        assert quote.status_code == 200
        assert quote.json()["feasible"] is True
        assert quote.json()["recommended_rider_id"] == str(rider_id)

    await app.state.engine.dispose()

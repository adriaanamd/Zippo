"""API integration tests for rider cash collection, remittance, and balance endpoints."""

from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient

from zippo_shared.bootstrap.app import create_app
from zippo_shared.config import Settings
from core_api.modules.cash.presentation.router import router as cash_router
from core_api.modules.catalog.domain.models import Product, Vendor
from core_api.modules.catalog.infrastructure.repositories import (
    SqlAlchemyProductRepository,
    SqlAlchemyVendorRepository,
)
from mobility_api.modules.dispatch.domain.models import Rider
from mobility_api.modules.dispatch.infrastructure.repositories import SqlAlchemyRiderRepository
from core_api.modules.identity.domain.models import User, UserRole
from core_api.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from core_api.modules.identity.infrastructure.security import JwtTokenService
from core_api.modules.orders.domain.models import Order, PayerMode
from zippo_shared.domain.enums import OrderStatus
from core_api.modules.orders.infrastructure.repositories import SqlAlchemyOrderRepository
from zippo_shared.domain.value_objects import GeoPoint, Money, TimeWindow, uuid7
from zippo_shared.infrastructure.database import Base


@pytest.mark.asyncio
async def test_rider_collect_cash_and_remit_api() -> None:
    settings = Settings(app_env="test", database_url="sqlite+aiosqlite:///:memory:")
    app = create_app(settings, routers=[cash_router])

    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    buyer_id, owner_id, rider_user_id = uuid7(), uuid7(), uuid7()
    vendor_id, product_id, rider_id, order_id = uuid7(), uuid7(), uuid7(), uuid7()
    now = datetime.now(UTC)

    async with app.state.session_factory() as session:
        user_repo = SqlAlchemyUserRepository(session)
        for uid, email, role in [
            (buyer_id, "mika@zippo.ph", UserRole.BUYER),
            (owner_id, "mila@zippo.ph", UserRole.VENDOR_OWNER),
            (rider_user_id, "bong@zippo.ph", UserRole.RIDER),
        ]:
            await user_repo.save(
                User(id=uid, email=email, password_hash="h", full_name=email, roles={role})
            )
        v = Vendor(
            id=vendor_id,
            owner_user_id=owner_id,
            shop_name="Harbor Blooms",
            description="",
            area="East Bajac-Bajac",
            address_line="10 Rizal Ave",
            point=GeoPoint(14.835, 120.283),
        )
        v.approve()
        await SqlAlchemyVendorRepository(session).save(v)
        await SqlAlchemyProductRepository(session).save(
            Product(
                id=product_id,
                vendor_id=vendor_id,
                category_name="Flowers",
                name="Bouquet",
                description="",
                price=Money.from_pesos(480),
                lead_time_minutes=30,
                stock_qty=5,
            )
        )
        r = Rider(id=rider_id, user_id=rider_user_id, full_name="Kuya Bong")
        r.verify()
        await SqlAlchemyRiderRepository(session).save(r)
        await SqlAlchemyOrderRepository(session).save(
            Order(
                id=order_id,
                order_code="ZP-240118",
                idempotency_key="idem-cash-1",
                buyer_id=buyer_id,
                vendor_id=vendor_id,
                product_id=product_id,
                quantity=1,
                unit_price=Money.from_pesos(480),
                delivery_fee=Money.from_pesos(60),
                service_fee=Money.from_pesos(15),
                prepay_fee=Money.zero(),
                discount=Money.zero(),
                payer_mode=PayerMode.BUYER_DROPOFF,
                window=TimeWindow(now - timedelta(minutes=30), now + timedelta(minutes=30)),
                recipient_name="Alex",
                recipient_address="Olongapo",
                recipient_point=GeoPoint(14.835, 120.283),
                status=OrderStatus.DELIVERED,
                created_at=now,
            )
        )
        await session.commit()

    token = JwtTokenService(secret_key=settings.jwt_secret_key).create_access_token(
        User(
            id=rider_user_id,
            email="bong@zippo.ph",
            password_hash="h",
            full_name="Kuya Bong",
            roles={UserRole.RIDER},
        )
    )
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        col = await client.post(f"/v1/rider/jobs/{order_id}/collect-cash", headers=headers)
        assert col.status_code == 200
        assert col.json()["collected_centavos"] == 55500

        bal = await client.get("/v1/rider/cash", headers=headers)
        assert bal.status_code == 200
        assert bal.json()["balance_centavos"] == 55500

        rem = await client.post(
            "/v1/rider/remittances",
            headers=headers,
            json={"remitted_centavos": 55500},
        )
        assert rem.status_code == 201
        assert rem.json()["status"] == "balanced"
        assert rem.json()["variance_centavos"] == 0

    await app.state.engine.dispose()

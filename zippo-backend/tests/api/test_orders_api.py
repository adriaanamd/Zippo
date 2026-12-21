"""API integration tests for orders lifecycle and SSE location privacy tracking."""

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
from mobility_api.modules.dispatch.domain.models import DeliveryAssignment, Rider, RiderLocationPing
from mobility_api.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyDeliveryAssignmentRepository,
    SqlAlchemyRiderLocationRepository,
    SqlAlchemyRiderRepository,
)
from core_api.modules.identity.domain.models import User, UserRole
from core_api.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from core_api.modules.identity.infrastructure.security import JwtTokenService
from zippo_shared.domain.enums import OrderStatus
from core_api.modules.orders.infrastructure.repositories import SqlAlchemyOrderRepository
from core_api.modules.orders.presentation.router import router as orders_router
from zippo_shared.domain.value_objects import GeoPoint, Money, uuid7
from zippo_shared.infrastructure.database import Base


@pytest.mark.asyncio
async def test_orders_api_cod_fulfillment_and_sse_privacy() -> None:
    settings = Settings(app_env="test", database_url="sqlite+aiosqlite:///:memory:")
    app = create_app(settings, routers=[orders_router])

    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    buyer_id, vendor_owner_id, rider_user_id = uuid7(), uuid7(), uuid7()
    vendor_id, product_id, rider_id = uuid7(), uuid7(), uuid7()
    now = datetime.now(UTC)

    async with app.state.session_factory() as session:
        user_repo = SqlAlchemyUserRepository(session)
        await user_repo.save(
            User(
                id=buyer_id,
                email="mika@zippo.ph",
                password_hash="h",
                full_name="Mika",
                phone="+639171232048",
                phone_verified=True,
                roles={UserRole.BUYER},
            )
        )
        await user_repo.save(
            User(
                id=vendor_owner_id,
                email="mila@zippo.ph",
                password_hash="h",
                full_name="Mila",
                roles={UserRole.VENDOR_OWNER},
            )
        )
        await user_repo.save(
            User(
                id=rider_user_id,
                email="bong@zippo.ph",
                password_hash="h",
                full_name="Bong",
                roles={UserRole.RIDER},
            )
        )
        v = Vendor(
            id=vendor_id,
            owner_user_id=vendor_owner_id,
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
                name="Blush Bouquet",
                description="",
                price=Money.from_pesos(480),
                lead_time_minutes=30,
                stock_qty=5,
            )
        )
        r = Rider(id=rider_id, user_id=rider_user_id, full_name="Kuya Bong")
        r.verify()
        await SqlAlchemyRiderRepository(session).save(r)
        await SqlAlchemyRiderLocationRepository(session).record(
            RiderLocationPing(
                id=uuid7(),
                rider_id=rider_id,
                point=GeoPoint(14.839, 120.285),
                recorded_at=now,
            )
        )
        await session.commit()

    jwt_svc = JwtTokenService(secret_key=settings.jwt_secret_key)
    buyer_tok = jwt_svc.create_access_token(
        User(
            id=buyer_id,
            email="mika@zippo.ph",
            password_hash="h",
            full_name="Mika",
            roles={UserRole.BUYER},
        )
    )
    vendor_tok = jwt_svc.create_access_token(
        User(
            id=vendor_owner_id,
            email="mila@zippo.ph",
            password_hash="h",
            full_name="Mila",
            roles={UserRole.VENDOR_OWNER},
        )
    )
    rider_tok = jwt_svc.create_access_token(
        User(
            id=rider_user_id,
            email="bong@zippo.ph",
            password_hash="h",
            full_name="Bong",
            roles={UserRole.RIDER},
        )
    )
    buyer_h = {"Authorization": f"Bearer {buyer_tok}", "Idempotency-Key": "idem-api-1"}
    vendor_h = {"Authorization": f"Bearer {vendor_tok}"}
    rider_h = {"Authorization": f"Bearer {rider_tok}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.post(
            "/v1/orders",
            headers=buyer_h,
            json={
                "product_id": str(product_id),
                "quantity": 1,
                "payer_mode": "buyer_dropoff",
                "delivery_fee_centavos": 6000,
                "window_start": (now + timedelta(hours=2)).isoformat(),
                "window_end": (now + timedelta(hours=3)).isoformat(),
                "recipient_name": "Alex Rivera",
                "recipient_address": "18 Rizal Ave",
                "recipient_lat": 14.835,
                "recipient_lng": 120.283,
            },
        )
        assert res.status_code == 201
        order_id = res.json()["id"]
        assert res.json()["total_php"] == 555.0

        # Before pickup, SSE hides rider location
        sse_before = await client.get(f"/v1/orders/{order_id}/track", headers=buyer_h)
        assert '"rider_location": null' in sse_before.text

        # Buyer /v1/orders also does not expose rider GPS
        buyer_orders = await client.get("/v1/orders", headers=buyer_h)
        assert buyer_orders.status_code == 200
        assert buyer_orders.json()[0]["rider_lat"] is None

        for st in ["accepted", "preparing", "ready"]:
            patch_res = await client.patch(
                f"/v1/vendor/orders/{order_id}",
                headers=vendor_h,
                json={"status": st},
            )
            assert patch_res.status_code == 200

        # Assign rider
        async with app.state.session_factory() as session:
            from uuid import UUID

            order_repo = SqlAlchemyOrderRepository(session)
            o = await order_repo.get_by_id(UUID(order_id))
            assert o is not None
            o.transition(OrderStatus.RIDER_ASSIGNED, actor_id=None, now=now)
            await order_repo.save(o)
            await SqlAlchemyDeliveryAssignmentRepository(session).save(
                DeliveryAssignment(
                    id=uuid7(),
                    order_id=o.id,
                    rider_id=rider_id,
                    assigned_at=now,
                )
            )
            await session.commit()

        # Store owner sees assigned rider's live GPS on /v1/vendor/orders
        vendor_orders = await client.get("/v1/vendor/orders", headers=vendor_h)
        assert vendor_orders.status_code == 200
        assert vendor_orders.json()[0]["assigned_rider_name"] == "Kuya Bong"
        assert vendor_orders.json()[0]["rider_lat"] == pytest.approx(14.839)
        assert vendor_orders.json()[0]["rider_lng"] == pytest.approx(120.285)

        pick_res = await client.post(f"/v1/rider/jobs/{order_id}/pickup", headers=rider_h)
        assert pick_res.status_code == 200

        # After pickup, SSE reveals live rider location
        sse_after = await client.get(f"/v1/orders/{order_id}/track", headers=buyer_h)
        assert "14.839" in sse_after.text

        deliv_res = await client.post(
            f"/v1/rider/jobs/{order_id}/deliver",
            headers=rider_h,
            json={"photo_url": "https://s3.zippo.ph/pod/1.jpg", "recipient_code": "1234"},
        )
        assert deliv_res.status_code == 200
        assert deliv_res.json()["status"] == "delivered"

    await app.state.engine.dispose()

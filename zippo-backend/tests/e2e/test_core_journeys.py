"""End-to-end API journey tests (PRD Section 5 J1-J5) against the full modular monolith."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from database.seed import seed_staging_data
from httpx import ASGITransport, AsyncClient
from tests.service_harness import create_microservice_test_gateway as create_full_app

from core_api.modules.identity.domain.models import User, UserRole
from core_api.modules.identity.infrastructure.repositories import (
    LoggingSmsOtpAdapter,
    SqlAlchemyUserRepository,
)
from core_api.modules.identity.infrastructure.security import JwtTokenService
from zippo_shared.config import Settings
from zippo_shared.infrastructure.database import Base


@pytest.mark.asyncio
async def test_full_e2e_gifting_cod_fulfillment_and_ops_journey() -> None:
    settings = Settings(app_env="test", database_url="sqlite+aiosqlite:///:memory:")
    app = create_full_app(settings)
    sms_spy = LoggingSmsOtpAdapter()
    app.state.sms_adapter = sms_spy

    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with app.state.session_factory() as session:
        await seed_staging_data(session)
        user_repo = SqlAlchemyUserRepository(session)
        buyer_user = await user_repo.get_by_email("mika@zippo.local")
        rider_user = await user_repo.get_by_email("rider1@zippo.local")
        admin_user = await user_repo.get_by_email("ops@zippo.local")
        assert buyer_user and rider_user and admin_user

    jwt_svc = JwtTokenService(secret_key=settings.jwt_secret_key)
    buyer_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(buyer_user)}"}
    rider_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(rider_user)}"}
    admin_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(admin_user)}"}

    now = datetime.now(UTC)
    candidate_start = now + timedelta(hours=3)
    manila_start = candidate_start.astimezone(ZoneInfo("Asia/Manila"))
    if not (7 <= manila_start.hour < 20):
        next_day = manila_start.date() + timedelta(days=1 if manila_start.hour >= 20 else 0)
        candidate_start = datetime(
            next_day.year,
            next_day.month,
            next_day.day,
            10,
            0,
            tzinfo=ZoneInfo("Asia/Manila"),
        ).astimezone(UTC)
    window_start = candidate_start.isoformat()
    window_end = (candidate_start + timedelta(hours=1)).isoformat()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # J1: Gift request -> top 3 budget-safe recommendations
        rec_res = await client.post(
            "/v1/gift-requests",
            headers=buyer_h,
            json={
                "occasion": "Birthday",
                "relationship": "Close friend",
                "age_band": "18-24",
                "budget_max_centavos": 60000,
                "delivery_area": "Central Olongapo",
                "window_start": window_start,
                "window_end": window_end,
            },
        )
        assert rec_res.status_code == 200
        picks = rec_res.json()["top_picks"]
        assert len(picks) == 3
        chosen = picks[0]
        assert chosen["price_centavos"] <= 60000

        # M3 delivery quote
        quote_res = await client.post(
            "/v1/delivery/quote",
            json={
                "vendor_lat": 14.835,
                "vendor_lng": 120.283,
                "dropoff_lat": 14.840,
                "dropoff_lng": 120.287,
                "prep_minutes": chosen["lead_time_minutes"],
                "window_start": window_start,
                "window_end": window_end,
            },
        )
        assert quote_res.status_code == 200
        assert quote_res.json()["feasible"] is True
        rider_id = quote_res.json()["recommended_rider_id"]

        # Place COD order (J2 surprise flag suppresses recipient code)
        order_res = await client.post(
            "/v1/orders",
            headers={**buyer_h, "Idempotency-Key": "e2e-order-1"},
            json={
                "product_id": chosen["product_id"],
                "quantity": 1,
                "payer_mode": "buyer_dropoff",
                "delivery_fee_centavos": 6000,
                "window_start": window_start,
                "window_end": window_end,
                "recipient_name": "Alex Rivera",
                "recipient_address": "18 Rizal Ave, East Bajac-Bajac",
                "recipient_lat": 14.840,
                "recipient_lng": 120.287,
                "is_surprise": True,
                "gift_message": "Surprise birthday gift!",
            },
        )
        assert order_res.status_code == 201
        order_id = order_res.json()["id"]
        total_c = order_res.json()["total_centavos"]

        # J3: Vendor accepts -> prepares -> marks ready (using vendor matching chosen product)
        # Find owner of chosen vendor
        async with app.state.session_factory() as session:
            from uuid import UUID

            from core_api.modules.catalog.infrastructure.repositories import (
                SqlAlchemyVendorRepository,
            )

            v = await SqlAlchemyVendorRepository(session).get_by_id(UUID(chosen["vendor_id"]))
            assert v is not None
            v_owner = await SqlAlchemyUserRepository(session).get_by_id(v.owner_user_id)
            assert v_owner is not None
            v_tok = jwt_svc.create_access_token(
                User(
                    id=v_owner.id,
                    email=v_owner.email,
                    password_hash="h",
                    full_name=v_owner.full_name,
                    roles={UserRole.VENDOR_OWNER},
                )
            )
            chosen_vendor_h = {"Authorization": f"Bearer {v_tok}"}

        for st in ["accepted", "preparing", "ready"]:
            assert (
                await client.patch(
                    f"/v1/vendor/orders/{order_id}",
                    headers=chosen_vendor_h,
                    json={"status": st},
                )
            ).status_code == 200

        # J5: Ops assigns rider -> J4: Rider picks up, delivers, collects cash, remits
        assert (
            await client.post(
                f"/v1/admin/orders/{order_id}/reassign",
                headers=admin_h,
                json={"rider_id": rider_id},
            )
        ).status_code == 200

        assert (
            await client.post(f"/v1/rider/jobs/{order_id}/pickup", headers=rider_h)
        ).status_code == 200
        assert (
            await client.post(
                f"/v1/rider/jobs/{order_id}/deliver",
                headers=rider_h,
                json={"photo_url": "https://s3.zippo.ph/pod/e2e.jpg"},
            )
        ).status_code == 200
        col_res = await client.post(f"/v1/rider/jobs/{order_id}/collect-cash", headers=rider_h)
        assert col_res.status_code == 200
        assert col_res.json()["collected_centavos"] == total_c

        rem_res = await client.post(
            "/v1/rider/remittances",
            headers=rider_h,
            json={"remitted_centavos": total_c},
        )
        assert rem_res.status_code == 201
        assert rem_res.json()["variance_centavos"] == 0

        metrics = await client.get("/v1/admin/metrics", headers=admin_h)
        assert metrics.status_code == 200
        assert metrics.json()["delivered_orders"] == 1
        assert metrics.json()["local_vendor_gmv_share"] == 1.0

    await app.state.engine.dispose()

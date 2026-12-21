"""Comprehensive API tests covering the complete driver/rider-side leg."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient

from tests.service_harness import create_microservice_test_gateway as create_full_app
from zippo_shared.config import Settings
from core_api.modules.cash.infrastructure.models import RiderCashBalanceORM
from core_api.modules.catalog.domain.models import Product, Vendor
from core_api.modules.catalog.infrastructure.repositories import (
    SqlAlchemyProductRepository,
    SqlAlchemyVendorRepository,
)
from mobility_api.modules.dispatch.application.coordinator import run_dispatch_and_late_risk_sweep
from mobility_api.modules.dispatch.application.use_cases import DispatchService
from mobility_api.modules.dispatch.domain.models import DispatchOffer, Rider
from mobility_api.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyDeliveryAssignmentRepository,
    SqlAlchemyDispatchOfferRepository,
    SqlAlchemyRiderDocumentRepository,
    SqlAlchemyRiderLocationRepository,
    SqlAlchemyRiderRepository,
    SqlAlchemyRiderShiftRepository,
    SqlAlchemyServiceZoneRepository,
)
from core_api.modules.identity.domain.models import User, UserRole
from core_api.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from core_api.modules.identity.infrastructure.security import JwtTokenService
from mobility_api.modules.intelligence.domain.m3_optimizer import RoadFactorTravelTimeAdapter
from zippo_shared.domain.value_objects import GeoPoint, Money, uuid7
from zippo_shared.infrastructure.database import Base
from zippo_shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo_shared.infrastructure.system_clock import SystemClock, Uuid7Generator


async def _setup_catalog(
    app: object,
    *,
    now: datetime,
) -> tuple[User, User, User, Vendor, Product]:
    buyer_id, vendor_owner_id, admin_id = uuid7(), uuid7(), uuid7()
    vendor_id, product_id = uuid7(), uuid7()
    async with app.state.session_factory() as session:  # type: ignore[attr-defined]
        u_repo = SqlAlchemyUserRepository(session)
        buyer = User(
            id=buyer_id,
            email="buyer@zippo.ph",
            password_hash="h",
            full_name="Buyer Mika",
            phone="+639171110001",
            phone_verified=True,
            roles={UserRole.BUYER},
            created_at=now,
        )
        v_owner = User(
            id=vendor_owner_id,
            email="vendor@zippo.ph",
            password_hash="h",
            full_name="Aling Mila",
            phone="+639171110002",
            phone_verified=True,
            roles={UserRole.VENDOR_OWNER},
            created_at=now,
        )
        admin = User(
            id=admin_id,
            email="ops@zippo.ph",
            password_hash="h",
            full_name="Ana Ops",
            roles={UserRole.OPS_ADMIN},
            created_at=now,
        )
        await u_repo.save(buyer)
        await u_repo.save(v_owner)
        await u_repo.save(admin)

        vendor = Vendor(
            id=vendor_id,
            owner_user_id=vendor_owner_id,
            shop_name="Harbor Blooms",
            description="Fresh gifts",
            area="East Bajac-Bajac",
            address_line="10 Rizal Ave",
            point=GeoPoint(14.835, 120.283),
        )
        vendor.approve()
        await SqlAlchemyVendorRepository(session).save(vendor)

        product = Product(
            id=product_id,
            vendor_id=vendor_id,
            category_name="Flowers",
            name="Blush Bouquet",
            description="Bouquet",
            price=Money.from_pesos(480),
            lead_time_minutes=15,
            stock_qty=10,
            is_food=False,
        )
        await SqlAlchemyProductRepository(session).save(product)
        await session.commit()
    return buyer, v_owner, admin, vendor, product


@pytest.mark.asyncio
async def test_rider_onboarding_auto_dispatch_pod_and_cash_lifecycle(tmp_path: Path) -> None:
    settings = Settings(
        app_env="test",
        database_url="sqlite+aiosqlite:///:memory:",
        uploads_dir=str(tmp_path / "uploads"),
    )
    app = create_full_app(settings)
    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    now = datetime.now(UTC)
    buyer, v_owner, admin, _vendor, product = await _setup_catalog(app, now=now)
    jwt_svc = JwtTokenService(secret_key=settings.jwt_secret_key)
    buyer_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(buyer)}"}
    vendor_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(v_owner)}"}
    admin_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(admin)}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Self-serve rider signup + onboarding + doc upload + ops verify
        reg1 = await client.post(
            "/v1/auth/register-rider",
            json={
                "email": "rider1@zippo.ph",
                "password": "Password123!",
                "full_name": "Kuya Bong",
            },
        )
        assert reg1.status_code == 201
        r1_h = {"Authorization": f"Bearer {reg1.json()['access_token']}"}

        prof1 = await client.post(
            "/v1/rider/profile",
            headers=r1_h,
            json={"full_name": "Kuya Bong", "vehicle_type": "motorcycle", "capacity_units": 4},
        )
        assert prof1.status_code == 201
        r1_id = prof1.json()["id"]

        # Unverified rider cannot go online
        assert (
            await client.post("/v1/rider/shift", headers=r1_h, json={"action": "start"})
        ).status_code == 403

        doc_up = await client.post(
            "/v1/rider/documents/upload",
            headers=r1_h,
            data={"doc_type": "Driver's license"},
            files={"file": ("license.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
        )
        assert doc_up.status_code == 201
        doc_url = doc_up.json()["file_url"]
        assert (await client.get(doc_url)).status_code == 200

        verify1 = await client.post(f"/v1/admin/riders/{r1_id}/verify", headers=admin_h)
        assert verify1.status_code == 200
        assert verify1.json()["verification_status"] == "verified"

        # Register & verify a second rider for cascade testing
        reg2 = await client.post(
            "/v1/auth/register-rider",
            json={
                "email": "rider2@zippo.ph",
                "password": "Password123!",
                "full_name": "Ate Liza",
            },
        )
        r2_h = {"Authorization": f"Bearer {reg2.json()['access_token']}"}
        prof2 = await client.post(
            "/v1/rider/profile",
            headers=r2_h,
            json={"full_name": "Ate Liza", "vehicle_type": "ebike", "capacity_units": 4},
        )
        r2_id = prof2.json()["id"]
        await client.post(f"/v1/admin/riders/{r2_id}/verify", headers=admin_h)

        # Both go online; r1 is closer to vendor
        assert (
            await client.post("/v1/rider/shift", headers=r1_h, json={"action": "start"})
        ).status_code == 200
        assert (
            await client.post("/v1/rider/shift", headers=r2_h, json={"action": "start"})
        ).status_code == 200
        await client.post(
            "/v1/rider/location", headers=r1_h, json={"lat": 14.8351, "lng": 120.2831}
        )
        await client.post(
            "/v1/rider/location", headers=r2_h, json={"lat": 14.8380, "lng": 120.2860}
        )

        # 2. Place non-surprise COD order with expected 4-digit PIN
        order_res = await client.post(
            "/v1/orders",
            headers={**buyer_h, "Idempotency-Key": "rider-leg-1"},
            json={
                "product_id": str(product.id),
                "quantity": 1,
                "payer_mode": "buyer_dropoff",
                "delivery_fee_centavos": 6000,
                "window_start": (now + timedelta(hours=1)).isoformat(),
                "window_end": (now + timedelta(hours=2)).isoformat(),
                "recipient_name": "Alex",
                "recipient_address": "18 Rizal Ave",
                "recipient_lat": 14.840,
                "recipient_lng": 120.287,
                "delivery_notes": "Green gate",
                "is_surprise": False,
                "expected_recipient_code": "7391",
            },
        )
        assert order_res.status_code == 201
        order_id = order_res.json()["id"]
        assert order_res.json()["recipient_pin"] == "7391"

        # 3. Vendor marks ready -> auto-dispatches offer to closest rider (r1)
        for st in ["accepted", "preparing", "ready"]:
            assert (
                await client.patch(
                    f"/v1/vendor/orders/{order_id}", headers=vendor_h, json={"status": st}
                )
            ).status_code == 200

        dash1 = await client.get("/v1/rider/dashboard", headers=r1_h)
        assert len(dash1.json()["pending_offers"]) == 1
        offer1_id = dash1.json()["pending_offers"][0]["id"]

        # r1 declines -> cascades automatically to r2
        dec = await client.post(f"/v1/rider/offers/{offer1_id}/decline", headers=r1_h)
        assert dec.status_code == 200
        assert dec.json()["cascaded"] is True

        dash2 = await client.get("/v1/rider/dashboard", headers=r2_h)
        assert len(dash2.json()["pending_offers"]) == 1
        offer2_id = dash2.json()["pending_offers"][0]["id"]
        assert (
            await client.post(f"/v1/rider/offers/{offer2_id}/accept", headers=r2_h)
        ).status_code == 200

        # 4. Pickup -> POD photo upload -> wrong PIN rejected -> right PIN accepted
        assert (
            await client.post(f"/v1/rider/jobs/{order_id}/pickup", headers=r2_h)
        ).status_code == 200

        pod_res = await client.post(
            f"/v1/rider/jobs/{order_id}/proof-photo",
            headers=r2_h,
            files={"file": ("pod.jpg", b"\xff\xd8\xff\xe0fakejpeg", "image/jpeg")},
        )
        assert pod_res.status_code == 201
        pod_url = pod_res.json()["photo_url"]
        assert (await client.get(pod_url)).status_code == 200

        bad_pin = await client.post(
            f"/v1/rider/jobs/{order_id}/deliver",
            headers=r2_h,
            json={"photo_url": pod_url, "recipient_code": "0000"},
        )
        assert bad_pin.status_code == 422

        good_deliv = await client.post(
            f"/v1/rider/jobs/{order_id}/deliver",
            headers=r2_h,
            json={"photo_url": pod_url, "recipient_code": "7391"},
        )
        assert good_deliv.status_code == 200

        # 5. Delivered order MUST stay in active_assignments until cash is collected
        dash2_after = await client.get("/v1/rider/dashboard", headers=r2_h)
        assert len(dash2_after.json()["active_assignments"]) == 1
        active_job = dash2_after.json()["active_assignments"][0]
        assert active_job["order_status"] == "delivered"
        assert active_job["product_name"] == "Blush Bouquet"
        assert active_job["delivery_notes"] == "Green gate"
        assert active_job["buyer_phone"] == "+639171110001"

        col_res = await client.post(f"/v1/rider/jobs/{order_id}/collect-cash", headers=r2_h)
        assert col_res.status_code == 200

        # After cash collection, job moves to completed_jobs with address masked
        dash2_final = await client.get("/v1/rider/dashboard", headers=r2_h)
        assert len(dash2_final.json()["active_assignments"]) == 0
        assert len(dash2_final.json()["completed_jobs"]) == 1
        assert "masked" in dash2_final.json()["completed_jobs"][0]["recipient_address"]
        assert dash2_final.json()["earnings_today_centavos"] == 6000

        # Cash details reflect earnings & netting
        cash_det = await client.get("/v1/rider/cash/details", headers=r2_h)
        assert cash_det.status_code == 200
        assert cash_det.json()["earnings_total_centavos"] == 6000
        assert cash_det.json()["net_remittance_centavos"] == 55500 - 6000

        # Carry-cap block check: force rider 2 balance to cap, then verify accept/claim blocked
        async with app.state.session_factory() as session:
            bal = await session.get(RiderCashBalanceORM, UUID(r2_id))
            assert bal is not None
            bal.balance_centavos = bal.carry_cap_centavos
            await session.commit()

        sse_ev = await client.get("/v1/rider/events", headers=r2_h)
        assert '"carry_cap_blocked": true' in sse_ev.text

        # Place second order and ensure r2 cannot claim while over carry cap
        order2_res = await client.post(
            "/v1/orders",
            headers={**buyer_h, "Idempotency-Key": "rider-leg-2"},
            json={
                "product_id": str(product.id),
                "quantity": 1,
                "payer_mode": "buyer_dropoff",
                "delivery_fee_centavos": 6000,
                "window_start": (now + timedelta(hours=2)).isoformat(),
                "window_end": (now + timedelta(hours=3)).isoformat(),
                "recipient_name": "Sam",
                "recipient_address": "22 Gordon Ave",
                "recipient_lat": 14.841,
                "recipient_lng": 120.288,
            },
        )
        o2_id = order2_res.json()["id"]
        for st in ["accepted", "preparing", "ready"]:
            await client.patch(
                f"/v1/vendor/orders/{o2_id}", headers=vendor_h, json={"status": st}
            )
        claim_blocked = await client.post(f"/v1/rider/jobs/{o2_id}/claim", headers=r2_h)
        assert claim_blocked.status_code == 403

        # Suspend rider check
        susp = await client.post(f"/v1/admin/riders/{r1_id}/suspend", headers=admin_h)
        assert susp.status_code == 200
        assert susp.json()["verification_status"] == "suspended"

    await app.state.engine.dispose()


@pytest.mark.asyncio
async def test_buyer_prepay_failed_delivery_strike_and_worker_sweep() -> None:
    settings = Settings(app_env="test", database_url="sqlite+aiosqlite:///:memory:")
    app = create_full_app(settings)
    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    now = datetime.now(UTC)
    buyer, v_owner, admin, _vendor, product = await _setup_catalog(app, now=now)

    rider_user_id = uuid7()
    rider_id = uuid7()
    async with app.state.session_factory() as session:
        await SqlAlchemyUserRepository(session).save(
            User(
                id=rider_user_id,
                email="bong@zippo.ph",
                password_hash="h",
                full_name="Kuya Bong",
                roles={UserRole.RIDER},
                created_at=now,
            )
        )
        r = Rider(id=rider_id, user_id=rider_user_id, full_name="Kuya Bong")
        r.verify()
        await SqlAlchemyRiderRepository(session).save(r)
        await session.commit()

    jwt_svc = JwtTokenService(secret_key=settings.jwt_secret_key)
    buyer_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(buyer)}"}
    vendor_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(v_owner)}"}
    rider_user = User(
        id=rider_user_id,
        email="bong@zippo.ph",
        password_hash="h",
        full_name="Kuya Bong",
        roles={UserRole.RIDER},
    )
    rider_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(rider_user)}"}
    admin_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(admin)}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (
            await client.post("/v1/rider/shift", headers=rider_h, json={"action": "start"})
        ).status_code == 200

        # 1. Buyer prepay order: pickup blocked until pre-pickup cash is collected
        prepay_res = await client.post(
            "/v1/orders",
            headers={**buyer_h, "Idempotency-Key": "prepay-1"},
            json={
                "product_id": str(product.id),
                "quantity": 1,
                "payer_mode": "buyer_prepay",
                "delivery_fee_centavos": 6000,
                "window_start": (now + timedelta(hours=1)).isoformat(),
                "window_end": (now + timedelta(hours=2)).isoformat(),
                "recipient_name": "Alex",
                "recipient_address": "18 Rizal Ave",
                "recipient_lat": 14.840,
                "recipient_lng": 120.287,
                "prepay_address": "Buyer Dorm, Gordon Ave",
                "prepay_lat": 14.832,
                "prepay_lng": 120.281,
                "is_surprise": True,
            },
        )
        assert prepay_res.status_code == 201
        prepay_oid = prepay_res.json()["id"]
        assert prepay_res.json()["prepay_address"] == "Buyer Dorm, Gordon Ave"

        for st in ["accepted", "preparing", "ready"]:
            await client.patch(
                f"/v1/vendor/orders/{prepay_oid}", headers=vendor_h, json={"status": st}
            )
        dash = await client.get("/v1/rider/dashboard", headers=rider_h)
        offer_id = dash.json()["pending_offers"][0]["id"]
        await client.post(f"/v1/rider/offers/{offer_id}/accept", headers=rider_h)

        # Pickup before collecting prepay cash fails
        blocked_pickup = await client.post(f"/v1/rider/jobs/{prepay_oid}/pickup", headers=rider_h)
        assert blocked_pickup.status_code == 409

        # Collect prepay cash while still RIDER_ASSIGNED
        pre_col = await client.post(f"/v1/rider/jobs/{prepay_oid}/collect-cash", headers=rider_h)
        assert pre_col.status_code == 200
        assert pre_col.json()["collected_centavos"] == 59000

        # Now pickup -> deliver auto-advances to cash_collected
        assert (
            await client.post(f"/v1/rider/jobs/{prepay_oid}/pickup", headers=rider_h)
        ).status_code == 200
        deliv = await client.post(
            f"/v1/rider/jobs/{prepay_oid}/deliver",
            headers=rider_h,
            json={"photo_url": "/v1/uploads/proofs/prepay.jpg"},
        )
        assert deliv.status_code == 200
        assert deliv.json()["status"] == "cash_collected"

        # 2. Refused at door logs event, completes assignment, and records buyer COD strike
        ref_res = await client.post(
            "/v1/orders",
            headers={**buyer_h, "Idempotency-Key": "refuse-1"},
            json={
                "product_id": str(product.id),
                "quantity": 1,
                "payer_mode": "buyer_dropoff",
                "delivery_fee_centavos": 6000,
                "window_start": (now + timedelta(hours=1)).isoformat(),
                "window_end": (now + timedelta(hours=2)).isoformat(),
                "recipient_name": "Alex",
                "recipient_address": "18 Rizal Ave",
                "recipient_lat": 14.840,
                "recipient_lng": 120.287,
                "is_surprise": True,
            },
        )
        ref_oid = ref_res.json()["id"]
        for st in ["accepted", "preparing", "ready"]:
            await client.patch(
                f"/v1/vendor/orders/{ref_oid}", headers=vendor_h, json={"status": st}
            )
        dash_r = await client.get("/v1/rider/dashboard", headers=rider_h)
        ref_offer = dash_r.json()["pending_offers"][0]["id"]
        await client.post(f"/v1/rider/offers/{ref_offer}/accept", headers=rider_h)
        await client.post(f"/v1/rider/jobs/{ref_oid}/pickup", headers=rider_h)

        fail_res = await client.post(
            f"/v1/rider/jobs/{ref_oid}/fail",
            headers=rider_h,
            json={
                "outcome": "refused_at_door",
                "reason": "Recipient refused package",
                "contact_attempts": 2,
                "waited_minutes": 10,
                "no_cash_available": True,
                "return_to_vendor": True,
            },
        )
        assert fail_res.status_code == 200
        assert fail_res.json()["status"] == "refused_at_door"

        customers = await client.get("/v1/admin/customers", headers=admin_h)
        assert customers.status_code == 200
        assert customers.json()[0]["strike_count"] == 1

        # 3. Sweep expires stale pending offer
        async with app.state.session_factory() as session:
            await SqlAlchemyDispatchOfferRepository(session).save(
                DispatchOffer(
                    id=uuid7(),
                    order_id=UUID(ref_oid),
                    rider_id=rider_id,
                    expires_at=now - timedelta(seconds=30),
                )
            )
            svc = DispatchService(
                riders=SqlAlchemyRiderRepository(session),
                rider_docs=SqlAlchemyRiderDocumentRepository(session),
                shifts=SqlAlchemyRiderShiftRepository(session),
                locations=SqlAlchemyRiderLocationRepository(session),
                zones=SqlAlchemyServiceZoneRepository(session),
                offers=SqlAlchemyDispatchOfferRepository(session),
                assignments=SqlAlchemyDeliveryAssignmentRepository(session),
                travel_times=RoadFactorTravelTimeAdapter(),
                clock=SystemClock(),
                ids=Uuid7Generator(),
                events=InMemoryEventBus(),
            )
            sweep = await run_dispatch_and_late_risk_sweep(session, svc)
            assert sweep["expired_offers"] == 1
            await session.commit()

    await app.state.engine.dispose()

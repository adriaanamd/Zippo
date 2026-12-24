"""Comprehensive API tests covering the complete vendor-side workflow (FR-VEN-01..07)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from tests.service_harness import create_microservice_test_gateway as create_full_app

from core_api.modules.cash.infrastructure.models import LedgerEntryORM
from core_api.modules.identity.domain.models import User, UserRole
from core_api.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from core_api.modules.identity.infrastructure.security import JwtTokenService
from core_api.modules.orders.infrastructure.models import OrderORM
from mobility_api.modules.dispatch.application.coordinator import run_dispatch_and_late_risk_sweep
from mobility_api.modules.dispatch.application.use_cases import DispatchService
from mobility_api.modules.dispatch.domain.models import Rider
from mobility_api.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyDeliveryAssignmentRepository,
    SqlAlchemyDispatchOfferRepository,
    SqlAlchemyRiderDocumentRepository,
    SqlAlchemyRiderLocationRepository,
    SqlAlchemyRiderRepository,
    SqlAlchemyRiderShiftRepository,
    SqlAlchemyServiceZoneRepository,
)
from mobility_api.modules.intelligence.domain.m3_optimizer import RoadFactorTravelTimeAdapter
from worker_service.notifications.application import NotificationService
from worker_service.notifications.infrastructure import (
    PostgresJobQueueAdapter,
    SqlAlchemyNotificationRepository,
    StubNotificationSender,
)
from zippo_shared.config import Settings
from zippo_shared.infrastructure.database import Base
from zippo_shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo_shared.infrastructure.system_clock import SystemClock, Uuid7Generator

PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
    b"\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82"
)


@pytest.mark.asyncio
async def test_vendor_onboarding_staff_catalog_sla_and_cod_payouts(tmp_path: Path) -> None:
    settings = Settings(
        app_env="test",
        database_url="sqlite+aiosqlite:///:memory:",
        uploads_dir=str(tmp_path / "uploads"),
        vendor_accept_timeout_seconds=300,
    )
    app = create_full_app(settings)
    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    now = datetime.now(UTC)
    buyer_id, staff_id, rider_uid, admin_id = (
        Uuid7Generator().next_id(),
        Uuid7Generator().next_id(),
        Uuid7Generator().next_id(),
        Uuid7Generator().next_id(),
    )
    rider_id = Uuid7Generator().next_id()
    async with app.state.session_factory() as session:
        u_repo = SqlAlchemyUserRepository(session)
        buyer = User(
            id=buyer_id,
            email="mika@zippo.ph",
            password_hash="h",
            full_name="Buyer Mika",
            phone="+639171110001",
            phone_verified=True,
            roles={UserRole.BUYER},
            created_at=now,
        )
        staff_user = User(
            id=staff_id,
            email="staff@bakehouse.ph",
            password_hash="h",
            full_name="Staff Bea",
            roles={UserRole.BUYER},
            created_at=now,
        )
        rider_user = User(
            id=rider_uid,
            email="bong@zippo.ph",
            password_hash="h",
            full_name="Kuya Bong",
            roles={UserRole.RIDER},
            created_at=now,
        )
        admin_user = User(
            id=admin_id,
            email="ops@zippo.ph",
            password_hash="h",
            full_name="Ana Ops",
            roles={UserRole.OPS_ADMIN},
            created_at=now,
        )
        for u in (buyer, staff_user, rider_user, admin_user):
            await u_repo.save(u)
        r = Rider(id=rider_id, user_id=rider_uid, full_name="Kuya Bong")
        r.verify()
        await SqlAlchemyRiderRepository(session).save(r)
        await session.commit()

    jwt_svc = JwtTokenService(secret_key=settings.jwt_secret_key)
    buyer_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(buyer)}"}
    rider_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(rider_user)}"}
    admin_h = {"Authorization": f"Bearer {jwt_svc.create_access_token(admin_user)}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Self-serve vendor registration & shop creation
        reg = await client.post(
            "/v1/auth/register-vendor",
            json={
                "email": "mila@bakehouse.ph",
                "password": "Password123!",
                "full_name": "Aling Mila",
            },
        )
        assert reg.status_code == 201
        vendor_h = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        prof = await client.post(
            "/v1/vendor/profile",
            headers=vendor_h,
            json={
                "shop_name": "Mila's Bakehouse",
                "description": "Local cakes",
                "area": "West Bajac-Bajac",
                "address_line": "12 Magsaysay Dr",
                "lat": 14.832,
                "lng": 120.281,
                "hourly_capacity": 2,
            },
        )
        assert prof.status_code == 201
        vendor_id = prof.json()["id"]
        assert prof.json()["approval_status"] == "pending_review"

        # 2. Multipart document & logo uploads
        doc_up = await client.post(
            "/v1/vendor/documents/upload",
            headers=vendor_h,
            data={"doc_type": "Business permit"},
            files={"file": ("permit.png", PNG_BYTES, "image/png")},
        )
        assert doc_up.status_code == 201
        doc_url = doc_up.json()["file_url"]
        assert (await client.get(doc_url)).status_code == 200

        logo_up = await client.post(
            "/v1/vendor/logo/upload",
            headers=vendor_h,
            files={"file": ("logo.png", PNG_BYTES, "image/png")},
        )
        assert logo_up.status_code == 200
        assert logo_up.json()["logo_url"].startswith("/v1/uploads/vendor-logos/")

        # 3. Admin reject -> approve syncs docs
        rej = await client.post(
            f"/v1/admin/vendors/{vendor_id}/reject",
            headers=admin_h,
            json={"reason": "Blur photo"},
        )
        assert rej.status_code == 200
        assert rej.json()["approval_status"] == "rejected"

        appv = await client.post(
            f"/v1/admin/vendors/{vendor_id}/approve",
            headers=admin_h,
            json={"reason": "Verified permit"},
        )
        assert appv.status_code == 200
        assert appv.json()["approval_status"] == "approved"
        docs_list = await client.get("/v1/vendor/documents", headers=vendor_h)
        assert docs_list.json()[0]["status"] == "approved"

        # 4. Staff invite + vendor_staff RBAC access
        add_staff = await client.post(
            "/v1/vendor/staff",
            headers=vendor_h,
            json={"email": "staff@bakehouse.ph"},
        )
        assert add_staff.status_code == 201
        staff_token = jwt_svc.create_access_token(
            User(
                id=staff_id,
                email="staff@bakehouse.ph",
                password_hash="h",
                full_name="Staff Bea",
                roles={UserRole.BUYER, UserRole.VENDOR_STAFF},
            )
        )
        staff_h = {"Authorization": f"Bearer {staff_token}"}
        staff_prof = await client.get("/v1/vendor/profile", headers=staff_h)
        assert staff_prof.status_code == 200
        assert staff_prof.json()["shop_name"] == "Mila's Bakehouse"

        # 5. Full product CRUD + image upload + archive/restore + CSV import
        img_up = await client.post(
            "/v1/vendor/products/image-upload",
            headers=staff_h,
            files={"file": ("cake.png", PNG_BYTES, "image/png")},
        )
        assert img_up.status_code == 201
        prod = await client.post(
            "/v1/vendor/products",
            headers=staff_h,
            json={
                "category_name": "Cakes",
                "name": "Ube Mini Cake",
                "description": "Soft ube sponge",
                "price_centavos": 50000,
                "lead_time_minutes": 45,
                "stock_qty": 3,
                "tier": "standard",
                "is_food": True,
                "allergen_info": "Dairy, eggs",
                "occasion_tags": ["Birthday"],
                "recipient_tags": ["Close friend"],
                "style_tags": ["sweet"],
                "image_url": img_up.json()["image_url"],
            },
        )
        assert prod.status_code == 201
        product_id = prod.json()["id"]

        patched = await client.patch(
            f"/v1/vendor/products/{product_id}",
            headers=staff_h,
            json={"name": "Ube Velvet Bento", "is_active": False},
        )
        assert patched.status_code == 200
        assert patched.json()["name"] == "Ube Velvet Bento"
        assert patched.json()["is_active"] is False

        restored = await client.patch(
            f"/v1/vendor/products/{product_id}",
            headers=staff_h,
            json={"is_active": True},
        )
        assert restored.status_code == 200

        csv_imp = await client.post(
            "/v1/vendor/products/import",
            headers=vendor_h,
            json={
                "csv_text": (
                    "name,category,price_php,lead_time_minutes,stock_qty,is_food,allergen_info\n"
                    "Cookie Box,Pastries,250,20,5,true,Wheat and dairy\n"
                )
            },
        )
        assert csv_imp.status_code == 201
        assert csv_imp.json()["imported_count"] == 1

        # 6. Operating hours & store pause + COD payout settings
        all_open_hours = [
            {"weekday": d, "open_time": "00:00", "close_time": "23:59", "is_closed": False}
            for d in range(7)
        ]
        assert (
            await client.put("/v1/vendor/hours", headers=vendor_h, json={"hours": all_open_hours})
        ).status_code == 200

        assert (
            await client.patch(
                "/v1/vendor/profile",
                headers=vendor_h,
                json={
                    "is_open": False,
                    "payout_method": "GCash",
                    "payout_account_name": "Mila Bakehouse",
                    "payout_account_number": "09171234567",
                    "payout_cadence": "twice_weekly",
                },
            )
        ).status_code == 200

        w_start = (now + timedelta(hours=2)).isoformat()
        w_end = (now + timedelta(hours=3)).isoformat()
        paused_order = await client.post(
            "/v1/orders",
            headers={**buyer_h, "Idempotency-Key": "v-paused-1"},
            json={
                "product_id": product_id,
                "quantity": 1,
                "payer_mode": "buyer_dropoff",
                "delivery_fee_centavos": 6000,
                "window_start": w_start,
                "window_end": w_end,
                "recipient_name": "Alex",
                "recipient_address": "18 Rizal Ave",
                "recipient_lat": 14.840,
                "recipient_lng": 120.287,
            },
        )
        assert paused_order.status_code == 409

        # Reopen store
        assert (
            await client.patch("/v1/vendor/profile", headers=vendor_h, json={"is_open": True})
        ).status_code == 200

        # 7. Order placed -> alert escalated -> reject restores stock
        o_rej = await client.post(
            "/v1/orders",
            headers={**buyer_h, "Idempotency-Key": "v-rej-1"},
            json={
                "product_id": product_id,
                "quantity": 2,
                "payer_mode": "buyer_dropoff",
                "delivery_fee_centavos": 6000,
                "window_start": w_start,
                "window_end": w_end,
                "recipient_name": "Alex",
                "recipient_address": "18 Secret St",
                "recipient_lat": 14.840,
                "recipient_lng": 120.287,
            },
        )
        assert o_rej.status_code == 201
        rej_id = o_rej.json()["id"]
        assert o_rej.json()["vendor_accept_deadline"] is not None

        alerts = await client.get("/v1/vendor/alerts", headers=vendor_h)
        assert alerts.status_code == 200
        assert any(a["template"] == "vendor.new_order_alert" for a in alerts.json())

        assert (
            await client.patch(
                f"/v1/vendor/orders/{rej_id}",
                headers=vendor_h,
                json={"status": "cancelled", "reason": "Out of boxes"},
            )
        ).status_code == 200
        prod_after_rej = await client.get(f"/v1/products/{product_id}")
        assert prod_after_rej.json()["stock_qty"] == 3

        # 8. Order accept -> report delay -> ready -> privacy masking
        o_main = await client.post(
            "/v1/orders",
            headers={**buyer_h, "Idempotency-Key": "v-main-1"},
            json={
                "product_id": product_id,
                "quantity": 1,
                "payer_mode": "buyer_dropoff",
                "delivery_fee_centavos": 6000,
                "window_start": w_start,
                "window_end": w_end,
                "recipient_name": "Alex",
                "recipient_address": "99 Private Lane",
                "recipient_lat": 14.841,
                "recipient_lng": 120.288,
                "expected_recipient_code": "1234",
            },
        )
        assert o_main.status_code == 201
        main_id = o_main.json()["id"]

        vendor_orders = await client.get("/v1/vendor/orders", headers=staff_h)
        assert vendor_orders.status_code == 200
        target_vo = next(o for o in vendor_orders.json() if o["id"] == main_id)
        assert target_vo["recipient_address"] == "Olongapo City (masked for recipient privacy)"
        assert target_vo["recipient_lat"] is None
        assert target_vo["recipient_lng"] is None

        assert (
            await client.patch(
                f"/v1/vendor/orders/{main_id}",
                headers=staff_h,
                json={"status": "accepted"},
            )
        ).status_code == 200

        delayed = await client.post(
            f"/v1/vendor/orders/{main_id}/delay",
            headers=staff_h,
            json={"delay_minutes": 20, "reason": "Oven batch delayed"},
        )
        assert delayed.status_code == 200
        assert delayed.json()["vendor_delay_minutes"] == 20
        assert delayed.json()["vendor_delay_reason"] == "Oven batch delayed"

        assert (
            await client.patch(
                f"/v1/vendor/orders/{main_id}",
                headers=staff_h,
                json={"status": "preparing"},
            )
        ).status_code == 200
        assert (
            await client.patch(
                f"/v1/vendor/orders/{main_id}",
                headers=staff_h,
                json={"status": "ready"},
            )
        ).status_code == 200

        # 9. Auto-expire unaccepted vendor order in worker sweep
        o_exp = await client.post(
            "/v1/orders",
            headers={**buyer_h, "Idempotency-Key": "v-exp-1"},
            json={
                "product_id": product_id,
                "quantity": 1,
                "payer_mode": "buyer_dropoff",
                "delivery_fee_centavos": 6000,
                "window_start": w_start,
                "window_end": w_end,
                "recipient_name": "Alex",
                "recipient_address": "18 Rizal Ave",
                "recipient_lat": 14.840,
                "recipient_lng": 120.287,
            },
        )
        assert o_exp.status_code == 201
        exp_id = UUID(o_exp.json()["id"])

        async with app.state.session_factory() as session:
            row = await session.get(OrderORM, exp_id)
            assert row is not None
            row.vendor_accept_deadline = now - timedelta(minutes=1)
            await session.commit()

        async with app.state.session_factory() as session:
            dispatch_svc = DispatchService(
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
            notifier = NotificationService(
                repo=SqlAlchemyNotificationRepository(session),
                sender=StubNotificationSender(),
                jobs=PostgresJobQueueAdapter(session),
                clock=SystemClock(),
                ids=Uuid7Generator(),
            )
            expired_res = await app.state.core_client.expire_pending_vendor_orders()
            assert expired_res["expired_vendor_orders"] == 1
            await run_dispatch_and_late_risk_sweep(session, dispatch_svc, notifier=notifier)
            await session.commit()

        # 10. Rider leg -> cash_remitted -> COD payout batch -> manual mark-paid
        assert (
            await client.post(
                f"/v1/admin/orders/{main_id}/reassign",
                headers=admin_h,
                json={"rider_id": str(rider_id)},
            )
        ).status_code == 200
        assert (
            await client.post(f"/v1/rider/jobs/{main_id}/pickup", headers=rider_h)
        ).status_code == 200
        assert (
            await client.post(
                f"/v1/rider/jobs/{main_id}/deliver",
                headers=rider_h,
                json={"photo_url": "https://s3.zippo.ph/pod.jpg", "recipient_code": "1234"},
            )
        ).status_code == 200
        col = await client.post(f"/v1/rider/jobs/{main_id}/collect-cash", headers=rider_h)
        assert col.status_code == 200
        collected_c = col.json()["collected_centavos"]
        rem = await client.post(
            "/v1/rider/remittances",
            headers=rider_h,
            json={"remitted_centavos": collected_c},
        )
        assert rem.status_code == 201

        summary_before = await client.get("/v1/vendor/payouts/summary", headers=vendor_h)
        assert summary_before.status_code == 200
        assert summary_before.json()["eligible_centavos"] == 44000  # 50000 - 12%
        assert len(summary_before.json()["per_order_breakdown"]) == 1
        assert summary_before.json()["per_order_breakdown"][0]["settlement_state"] == "eligible"

        gen = await client.post("/v1/admin/payouts/generate", headers=admin_h, json={})
        assert gen.status_code == 201
        assert gen.json()["generated_count"] == 1
        payout_id = gen.json()["payout_ids"][0]

        paid = await client.post(
            f"/v1/admin/payouts/{payout_id}/mark-paid",
            headers=admin_h,
            json={"transfer_reference": "GCASH-REF-998811"},
        )
        assert paid.status_code == 200
        assert paid.json()["status"] == "paid"
        assert paid.json()["transfer_reference"] == "GCASH-REF-998811"

        summary_after = await client.get("/v1/vendor/payouts/summary", headers=vendor_h)
        assert summary_after.json()["eligible_centavos"] == 0
        assert summary_after.json()["payouts"][0]["status"] == "paid"
        assert summary_after.json()["per_order_breakdown"][0]["settlement_state"] == "settled"

        # Verify double-entry ledger remains strictly balanced
        async with app.state.session_factory() as session:
            entries = (await session.execute(select(LedgerEntryORM))).scalars().all()
            assert sum(e.debit_centavos for e in entries) == sum(e.credit_centavos for e in entries)

        # 11. Vendor analytics + staff removal
        analytics = await client.get("/v1/vendor/analytics", headers=vendor_h)
        assert analytics.status_code == 200
        assert analytics.json()["completed_orders"] == 1
        assert analytics.json()["total_gmv_centavos"] == 50000

        assert (
            await client.delete(f"/v1/vendor/staff/{staff_id}", headers=vendor_h)
        ).status_code == 204
        assert (await client.get("/v1/vendor/profile", headers=staff_h)).status_code == 403

        # Suppress unused import warning on ZoneInfo in case needed for tz check
        assert ZoneInfo("Asia/Manila").key == "Asia/Manila"

    await app.state.engine.dispose()

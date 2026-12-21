"""API integration tests for /v1/admin/* operations console and RBAC checks."""

import pytest
from httpx import ASGITransport, AsyncClient

from zippo_shared.bootstrap.app import create_app
from zippo_shared.config import Settings
from core_api.modules.admin.router import router as admin_router
from core_api.modules.catalog.domain.models import Vendor
from core_api.modules.catalog.infrastructure.repositories import SqlAlchemyVendorRepository
from core_api.modules.identity.domain.models import User, UserRole
from core_api.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from core_api.modules.identity.infrastructure.security import JwtTokenService
from zippo_shared.domain.value_objects import GeoPoint, uuid7
from zippo_shared.infrastructure.database import Base


@pytest.mark.asyncio
async def test_admin_rbac_approvals_metrics_and_audit_logs() -> None:
    settings = Settings(app_env="test", database_url="sqlite+aiosqlite:///:memory:")
    app = create_app(settings, routers=[admin_router])

    async with app.state.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    admin_id, owner_id, buyer_id, vendor_id = uuid7(), uuid7(), uuid7(), uuid7()
    async with app.state.session_factory() as session:
        user_repo = SqlAlchemyUserRepository(session)
        await user_repo.save(
            User(
                id=admin_id,
                email="ops@zippo.ph",
                password_hash="h",
                full_name="Ana Ops",
                roles={UserRole.OPS_ADMIN},
            )
        )
        await user_repo.save(
            User(
                id=owner_id,
                email="mila@zippo.ph",
                password_hash="h",
                full_name="Mila",
                roles={UserRole.VENDOR_OWNER},
            )
        )
        await SqlAlchemyVendorRepository(session).save(
            Vendor(
                id=vendor_id,
                owner_user_id=owner_id,
                shop_name="Harbor Blooms",
                description="",
                area="East Bajac-Bajac",
                address_line="10 Rizal Ave",
                point=GeoPoint(14.835, 120.283),
            )
        )
        await session.commit()

    jwt_svc = JwtTokenService(secret_key=settings.jwt_secret_key)
    buyer_tok = jwt_svc.create_access_token(
        User(
            id=buyer_id,
            email="b@zippo.ph",
            password_hash="h",
            full_name="B",
            roles={UserRole.BUYER},
        )
    )
    admin_tok = jwt_svc.create_access_token(
        User(
            id=admin_id,
            email="ops@zippo.ph",
            password_hash="h",
            full_name="Ana Ops",
            roles={UserRole.OPS_ADMIN},
        )
    )

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        denied = await client.get(
            "/v1/admin/metrics",
            headers={"Authorization": f"Bearer {buyer_tok}"},
        )
        assert denied.status_code == 403

        admin_h = {"Authorization": f"Bearer {admin_tok}"}
        app_res = await client.post(f"/v1/admin/vendors/{vendor_id}/approve", headers=admin_h)
        assert app_res.status_code == 200
        assert app_res.json()["approval_status"] == "approved"

        cfg_res = await client.post(
            "/v1/admin/config/versions",
            headers=admin_h,
            json={"version_tag": "v1.4", "payload": {"offer_timeout": 45}},
        )
        assert cfg_res.status_code == 201

        logs = await client.get("/v1/admin/audit-logs", headers=admin_h)
        assert logs.status_code == 200
        assert len(logs.json()) == 2

    await app.state.engine.dispose()

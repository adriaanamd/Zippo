"""FastAPI inbound HTTP adapter for /v1/admin/* operations console (PRD 7.7)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from zippo.modules.admin.application import AdminService
from zippo.modules.admin.infrastructure import (
    SqlAlchemyAuditLogRepository,
    SqlAlchemyConfigVersionRepository,
    SqlAlchemyFeatureFlagRepository,
)
from zippo.modules.cash.infrastructure.repositories import SqlAlchemyCashRemittanceRepository
from zippo.modules.catalog.infrastructure.repositories import (
    SqlAlchemyProductRepository,
    SqlAlchemyVendorRepository,
)
from zippo.modules.dispatch.infrastructure.repositories import SqlAlchemyRiderRepository
from zippo.modules.dispatch.presentation.router import get_dispatch_service
from zippo.modules.identity.domain.models import UserRole
from zippo.modules.identity.presentation.dependencies import (
    AuthPrincipal,
    get_db_session,
    require_roles,
)
from zippo.modules.orders.infrastructure.repositories import SqlAlchemyOrderRepository
from zippo.shared.infrastructure.system_clock import SystemClock, Uuid7Generator

router = APIRouter(prefix="/v1/admin", tags=["admin"])


def get_admin_service(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> AdminService:
    return AdminService(
        audit_logs=SqlAlchemyAuditLogRepository(session),
        configs=SqlAlchemyConfigVersionRepository(session),
        flags=SqlAlchemyFeatureFlagRepository(session),
        vendors=SqlAlchemyVendorRepository(session),
        products=SqlAlchemyProductRepository(session),
        riders=SqlAlchemyRiderRepository(session),
        orders=SqlAlchemyOrderRepository(session),
        remittances=SqlAlchemyCashRemittanceRepository(session),
        dispatch=get_dispatch_service(request, session),
        clock=SystemClock(),
        ids=Uuid7Generator(),
    )


class ReassignRequest(BaseModel):
    rider_id: UUID


class ConfigPublishRequest(BaseModel):
    version_tag: str
    payload: dict[str, Any]


class FeatureFlagRequest(BaseModel):
    enabled: bool
    payload: dict[str, Any] = {}


class ZoneCreateRequest(BaseModel):
    name: str
    base_fee_centavos: int
    polygon: list[tuple[float, float]]


@router.post("/vendors/{vendor_id}/approve")
async def approve_vendor(
    vendor_id: UUID,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    vendor = await service.approve_vendor(actor_id=principal.user_id, vendor_id=vendor_id)
    return {"id": str(vendor.id), "approval_status": vendor.approval_status.value}


@router.post("/riders/{rider_id}/verify")
async def verify_rider(
    rider_id: UUID,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    rider = await service.verify_rider(actor_id=principal.user_id, rider_id=rider_id)
    return {"id": str(rider.id), "verification_status": rider.verification_status.value}


@router.post("/orders/{order_id}/reassign")
async def reassign_order(
    order_id: UUID,
    payload: ReassignRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    return await service.reassign_order_rider(
        actor_id=principal.user_id,
        order_id=order_id,
        new_rider_id=payload.rider_id,
    )


@router.post("/remittances/{remittance_id}/reconcile")
async def reconcile_remittance(
    remittance_id: UUID,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    rem = await service.reconcile_remittance(
        actor_id=principal.user_id,
        remittance_id=remittance_id,
    )
    return {"id": str(rem.id), "status": rem.status}


@router.post("/zones", status_code=201)
async def create_service_zone(
    payload: ZoneCreateRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, str]:
    zone = await service._dispatch.create_zone(
        name=payload.name,
        base_fee_centavos=payload.base_fee_centavos,
        polygon=payload.polygon,
    )
    return {"id": str(zone.id), "name": zone.name}


@router.post("/config/versions", status_code=201)
async def publish_config_version(
    payload: ConfigPublishRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, object]:
    cfg = await service.publish_config_version(
        actor_id=principal.user_id,
        version_tag=payload.version_tag,
        payload=payload.payload,
    )
    return {"version_tag": cfg.version_tag, "payload": cfg.payload}


@router.put("/feature-flags/{key}")
async def update_feature_flag(
    key: str,
    payload: FeatureFlagRequest,
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, object]:
    flag = await service.set_feature_flag(
        actor_id=principal.user_id,
        key=key,
        enabled=payload.enabled,
        payload=payload.payload,
    )
    return {"key": flag.key, "enabled": flag.enabled}


@router.get("/overview")
async def get_admin_overview(
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, object]:
    metrics = await service.get_metrics_dashboard()
    orders = await service._orders.list_all()
    vendors = await service._vendors.list_all()
    riders = await service._riders.list_all()
    zones = await service._dispatch.list_zones()
    configs = await service._configs.list_versions()
    audits = await service._audit.list_recent(limit=25)
    return {
        "metrics": metrics,
        "orders": [
            {
                "id": str(o.id),
                "order_code": o.order_code,
                "status": o.status.value,
                "total_centavos": o.total.centavos,
                "recipient_name": o.recipient_name,
            }
            for o in orders[:20]
        ],
        "vendors": [
            {
                "id": str(v.id),
                "shop_name": v.shop_name,
                "area": v.area,
                "approval_status": v.approval_status.value,
            }
            for v in vendors
        ],
        "riders": [
            {
                "id": str(r.id),
                "full_name": r.full_name,
                "verification_status": r.verification_status.value,
            }
            for r in riders
        ],
        "zones": [
            {"id": str(z.id), "name": z.name, "base_fee_centavos": z.base_fee.centavos}
            for z in zones
        ],
        "config_versions": [
            {"version_tag": c.version_tag, "payload": c.payload} for c in configs
        ],
        "audit_logs": [
            {
                "id": str(e.id),
                "action": e.action,
                "target_type": e.target_type,
                "target_id": e.target_id,
                "created_at": e.created_at.isoformat(),
            }
            for e in audits
        ],
    }


@router.get("/metrics")
async def get_metrics_dashboard(
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> dict[str, object]:
    return await service.get_metrics_dashboard()


@router.get("/audit-logs")
async def list_audit_logs(
    principal: AuthPrincipal = Depends(require_roles(UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN)),
    service: AdminService = Depends(get_admin_service),
) -> list[dict[str, object]]:
    entries = await service._audit.list_recent()
    return [
        {
            "id": str(e.id),
            "actor_id": str(e.actor_id) if e.actor_id else None,
            "action": e.action,
            "target_type": e.target_type,
            "target_id": e.target_id,
            "before_state": e.before_state,
            "after_state": e.after_state,
            "created_at": e.created_at.isoformat(),
        }
        for e in entries
    ]

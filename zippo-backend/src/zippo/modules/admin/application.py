"""Admin & Ops Console application use cases (FR-ADM-01..06)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from zippo.modules.admin.domain import (
    AuditLogEntry,
    AuditLogRepository,
    ConfigVersion,
    ConfigVersionRepository,
    FeatureFlag,
    FeatureFlagRepository,
    compute_gini,
)
from zippo.modules.cash.domain.models import CashRemittance
from zippo.modules.cash.domain.ports import CashRemittanceRepository
from zippo.modules.catalog.domain.models import Product, Vendor, VendorApprovalStatus
from zippo.modules.catalog.domain.ports import (
    ProductRepository,
    VendorDocumentRepository,
    VendorRepository,
)
from zippo.modules.dispatch.application.use_cases import DispatchService
from zippo.modules.dispatch.domain.models import Rider
from zippo.modules.dispatch.domain.ports import RiderRepository
from zippo.modules.orders.domain.ports import OrderRepository
from zippo.modules.orders.domain.state_machine import OrderStatus
from zippo.shared.application.ports import Clock, IdGenerator
from zippo.shared.domain.exceptions import ConflictError, NotFoundError, ValidationError


class AdminService:
    """Orchestrates ops approvals, dispatch overrides, config versioning, and audit logging."""

    def __init__(
        self,
        *,
        audit_logs: AuditLogRepository,
        configs: ConfigVersionRepository,
        flags: FeatureFlagRepository,
        vendors: VendorRepository,
        products: ProductRepository,
        riders: RiderRepository,
        orders: OrderRepository,
        remittances: CashRemittanceRepository,
        dispatch: DispatchService,
        clock: Clock,
        ids: IdGenerator,
        vendor_docs: VendorDocumentRepository | None = None,
    ) -> None:
        self._audit = audit_logs
        self._configs = configs
        self._flags = flags
        self._vendors = vendors
        self._vendor_docs = vendor_docs
        self._products = products
        self._riders = riders
        self._orders = orders
        self._remittances = remittances
        self._dispatch = dispatch
        self._clock = clock
        self._ids = ids

    async def approve_vendor(
        self,
        *,
        actor_id: UUID,
        vendor_id: UUID,
        reason: str = "",
    ) -> Vendor:
        vendor = await self._vendors.get_by_id(vendor_id)
        if vendor is None:
            raise NotFoundError("Vendor not found")
        before = {"approval_status": vendor.approval_status.value}
        vendor.approve()
        await self._vendors.save(vendor)
        if self._vendor_docs is not None:
            for doc in await self._vendor_docs.list_by_vendor(vendor.id):
                if doc.status != VendorApprovalStatus.APPROVED:
                    doc.status = VendorApprovalStatus.APPROVED
                    await self._vendor_docs.save(doc)
        after: dict[str, Any] = {"approval_status": vendor.approval_status.value}
        if reason.strip():
            after["reason"] = reason.strip()
        await self._log(
            actor_id=actor_id,
            action="vendor.approve",
            target_type="vendor",
            target_id=str(vendor.id),
            before=before,
            after=after,
        )
        return vendor

    async def reject_vendor(
        self,
        *,
        actor_id: UUID,
        vendor_id: UUID,
        reason: str = "",
    ) -> Vendor:
        vendor = await self._vendors.get_by_id(vendor_id)
        if vendor is None:
            raise NotFoundError("Vendor not found")
        before = {"approval_status": vendor.approval_status.value}
        vendor.reject()
        await self._vendors.save(vendor)
        if self._vendor_docs is not None:
            for doc in await self._vendor_docs.list_by_vendor(vendor.id):
                if doc.status == VendorApprovalStatus.PENDING_REVIEW:
                    doc.status = VendorApprovalStatus.REJECTED
                    await self._vendor_docs.save(doc)
        after: dict[str, Any] = {"approval_status": vendor.approval_status.value}
        if reason.strip():
            after["reason"] = reason.strip()
        await self._log(
            actor_id=actor_id,
            action="vendor.reject",
            target_type="vendor",
            target_id=str(vendor.id),
            before=before,
            after=after,
        )
        return vendor

    async def suspend_vendor(
        self,
        *,
        actor_id: UUID,
        vendor_id: UUID,
        reason: str = "",
    ) -> Vendor:
        vendor = await self._vendors.get_by_id(vendor_id)
        if vendor is None:
            raise NotFoundError("Vendor not found")
        before = {"approval_status": vendor.approval_status.value}
        vendor.suspend()
        await self._vendors.save(vendor)
        after: dict[str, Any] = {"approval_status": vendor.approval_status.value}
        if reason.strip():
            after["reason"] = reason.strip()
        await self._log(
            actor_id=actor_id,
            action="vendor.suspend",
            target_type="vendor",
            target_id=str(vendor.id),
            before=before,
            after=after,
        )
        return vendor

    async def verify_rider(
        self, *, actor_id: UUID, rider_id: UUID, reason: str = ""
    ) -> Rider:
        rider = await self._riders.get_by_id(rider_id)
        if rider is None:
            raise NotFoundError("Rider not found")
        before = {"verification_status": rider.verification_status.value}
        rider.verify()
        await self._riders.save(rider)
        docs = await self._dispatch._rider_docs.list_by_rider(rider.id)
        for doc in docs:
            if doc.status != rider.verification_status:
                doc.status = rider.verification_status
                await self._dispatch._rider_docs.save(doc)
        after: dict[str, Any] = {"verification_status": rider.verification_status.value}
        if reason.strip():
            after["reason"] = reason.strip()
        await self._log(
            actor_id=actor_id,
            action="rider.verify",
            target_type="rider",
            target_id=str(rider.id),
            before=before,
            after=after,
        )
        return rider

    async def suspend_rider(
        self, *, actor_id: UUID, rider_id: UUID, reason: str = ""
    ) -> Rider:
        rider = await self._riders.get_by_id(rider_id)
        if rider is None:
            raise NotFoundError("Rider not found")
        if await self._dispatch._assignments.list_active_for_rider(rider.id):
            raise ConflictError("Reassign the rider's active delivery before suspension")
        before = {"verification_status": rider.verification_status.value}
        active_shift = await self._dispatch._shifts.get_active_shift(rider.id)
        if active_shift is not None:
            await self._dispatch.end_shift(user_id=rider.user_id)
        rider.suspend()
        await self._riders.save(rider)
        after: dict[str, Any] = {"verification_status": rider.verification_status.value}
        if reason.strip():
            after["reason"] = reason.strip()
        await self._log(
            actor_id=actor_id,
            action="rider.suspend",
            target_type="rider",
            target_id=str(rider.id),
            before=before,
            after=after,
        )
        return rider

    async def reassign_order_rider(
        self,
        *,
        actor_id: UUID,
        order_id: UUID,
        new_rider_id: UUID,
    ) -> dict[str, str]:
        order = await self._orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Order not found")
        now = self._clock.now()
        before_status = order.status.value
        if order.status in {
            OrderStatus.READY,
            OrderStatus.NEEDS_DISPATCH,
            OrderStatus.FAILED_DELIVERY,
        }:
            ev = order.transition(
                OrderStatus.RIDER_ASSIGNED,
                actor_id=actor_id,
                now=now,
                reason="Ops manual assignment",
            )
            await self._orders.save(order)
            await self._orders.append_event(ev)

        assignment = await self._dispatch.reassign_order(
            order_id=order_id, new_rider_id=new_rider_id
        )
        await self._log(
            actor_id=actor_id,
            action="order.reassign",
            target_type="order",
            target_id=str(order_id),
            before={"status": before_status},
            after={"status": order.status.value, "rider_id": str(new_rider_id)},
        )
        return {"assignment_id": str(assignment.id), "rider_id": str(new_rider_id)}

    async def reconcile_remittance(
        self,
        *,
        actor_id: UUID,
        remittance_id: UUID,
        resolution_status: str = "reconciled",
        reason: str = "",
    ) -> CashRemittance:
        items = await self._remittances.list_all()
        target = next((r for r in items if r.id == remittance_id), None)
        if target is None:
            raise NotFoundError("Remittance record not found")
        if target.status not in {"balanced", "variance_pending", "pending"}:
            raise ConflictError("Remittance has already been resolved")
        if target.variance.centavos != 0 and (
            resolution_status != "variance_resolved" or not reason.strip()
        ):
            raise ValidationError("A variance requires a resolution note")
        if target.variance.centavos == 0 and resolution_status != "reconciled":
            raise ValidationError("A balanced remittance must be marked reconciled")
        before = {"status": target.status, "variance_centavos": target.variance.centavos}
        target.status = resolution_status
        target.reconciled_by = actor_id
        await self._remittances.save(target)
        await self._log(
            actor_id=actor_id,
            action="cash.reconcile",
            target_type="remittance",
            target_id=str(target.id),
            before=before,
            after={"status": target.status, "reason": reason.strip()},
        )
        return target

    async def publish_config_version(
        self,
        *,
        actor_id: UUID,
        version_tag: str,
        payload: dict[str, Any],
    ) -> ConfigVersion:
        prev = await self._configs.get_latest()
        cfg = ConfigVersion(
            id=self._ids.next_id(),
            version_tag=version_tag,
            payload=payload,
            created_by=actor_id,
            created_at=self._clock.now(),
        )
        await self._configs.save(cfg)
        await self._log(
            actor_id=actor_id,
            action="config.publish",
            target_type="config_version",
            target_id=version_tag,
            before=prev.payload if prev else None,
            after=payload,
        )
        return cfg

    async def set_feature_flag(
        self,
        *,
        actor_id: UUID,
        key: str,
        enabled: bool,
        payload: dict[str, Any] | None = None,
    ) -> FeatureFlag:
        flag = FeatureFlag(
            key=key,
            enabled=enabled,
            payload=payload or {},
            updated_at=self._clock.now(),
        )
        await self._flags.save(flag)
        await self._log(
            actor_id=actor_id,
            action="feature_flag.update",
            target_type="feature_flag",
            target_id=key,
            before=None,
            after={"enabled": enabled, "payload": payload or {}},
        )
        return flag

    async def get_metrics_dashboard(self) -> dict[str, object]:
        """Compute Section 3.3 North Star & fairness Gini panel."""
        orders = await self._orders.list_all()
        delivered = [
            o
            for o in orders
            if o.status
            in {OrderStatus.DELIVERED, OrderStatus.CASH_COLLECTED, OrderStatus.CASH_REMITTED}
        ]
        on_time = sum(1 for o in delivered if o.events and o.events[-1].created_at <= o.window.end)
        on_time_rate = round(on_time / len(delivered), 4) if delivered else 1.0

        vendors = await self._vendors.list_all()
        vendor_impressions: list[int] = []
        vendor_exposure_distribution: list[dict[str, int | str]] = []
        for v in vendors:
            prods: list[Product] = await self._products.list_by_vendor(v.id)
            impressions = sum(p.impression_count for p in prods)
            if v.approval_status == VendorApprovalStatus.APPROVED:
                vendor_impressions.append(impressions)
                vendor_exposure_distribution.append(
                    {"vendor_name": v.shop_name, "impressions": impressions}
                )

        local_gmv = sum(
            o.subtotal.centavos
            for o in delivered
            if any(v.id == o.vendor_id and v.is_local for v in vendors)
        )
        total_gmv = sum(o.subtotal.centavos for o in delivered)
        local_share = round(local_gmv / total_gmv, 4) if total_gmv else 1.0

        return {
            "total_orders": len(orders),
            "delivered_orders": len(delivered),
            "on_time_rate": on_time_rate,
            "local_vendor_gmv_share": local_share,
            "vendor_exposure_gini": compute_gini(vendor_impressions),
            "vendor_exposure_distribution": sorted(
                vendor_exposure_distribution,
                key=lambda row: int(row["impressions"]),
                reverse=True,
            ),
        }

    async def _log(
        self,
        *,
        actor_id: UUID,
        action: str,
        target_type: str,
        target_id: str,
        before: dict[str, Any] | None,
        after: dict[str, Any] | None,
    ) -> None:
        await self._audit.append(
            AuditLogEntry(
                id=self._ids.next_id(),
                actor_id=actor_id,
                action=action,
                target_type=target_type,
                target_id=target_id,
                before_state=before,
                after_state=after,
                created_at=self._clock.now(),
            )
        )

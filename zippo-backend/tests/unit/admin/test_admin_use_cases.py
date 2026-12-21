"""Unit tests for Admin domain Gini fairness, audit logging, and config versioning."""

from datetime import UTC, datetime
from uuid import UUID

import pytest

from core_api.modules.admin.application import AdminService
from core_api.modules.admin.domain import (
    AuditLogEntry,
    ConfigVersion,
    FeatureFlag,
    compute_gini,
)
from core_api.modules.cash.domain.models import CashRemittance
from core_api.modules.catalog.domain.models import Product, Vendor
from mobility_api.modules.dispatch.domain.models import Rider
from core_api.modules.orders.domain.models import Order, OrderEvent
from zippo_shared.domain.value_objects import GeoPoint, Money
from zippo_shared.infrastructure.system_clock import FixedClock, Uuid7Generator


class _MemAuditRepo:
    def __init__(self) -> None:
        self.items: list[AuditLogEntry] = []

    async def append(self, entry: AuditLogEntry) -> None:
        self.items.append(entry)

    async def list_recent(self, *, limit: int = 100) -> list[AuditLogEntry]:
        return self.items[-limit:]


class _MemCfgRepo:
    def __init__(self) -> None:
        self.items: list[ConfigVersion] = []

    async def list_versions(self) -> list[ConfigVersion]:
        return self.items

    async def get_latest(self) -> ConfigVersion | None:
        return self.items[-1] if self.items else None

    async def save(self, cfg: ConfigVersion) -> None:
        self.items.append(cfg)


class _MemFlagRepo:
    def __init__(self) -> None:
        self.items: dict[str, FeatureFlag] = {}

    async def list_all(self) -> list[FeatureFlag]:
        return list(self.items.values())

    async def save(self, flag: FeatureFlag) -> None:
        self.items[flag.key] = flag


class _MemVendorRepo:
    def __init__(self, vendor: Vendor) -> None:
        self._v = vendor

    async def get_by_id(self, vendor_id: UUID) -> Vendor | None:
        return self._v if vendor_id == self._v.id else None

    async def get_by_owner(self, owner_user_id: UUID) -> Vendor | None:
        return None

    async def list_all(self) -> list[Vendor]:
        return [self._v]

    async def save(self, vendor: Vendor) -> None:
        self._v = vendor


class _MemProdRepo:
    async def get_by_id(self, product_id: UUID) -> Product | None:
        return None

    async def list_by_vendor(self, vendor_id: UUID) -> list[Product]:
        return []

    async def list_active_within_budget(self, *, budget_max_centavos: int) -> list[Product]:
        return []

    async def save(self, product: Product) -> None:
        pass

    async def increment_impressions(self, product_ids: list[UUID]) -> None:
        pass


class _MemRiderRepo:
    async def get_by_id(self, rider_id: UUID) -> Rider | None:
        return None

    async def get_by_user(self, user_id: UUID) -> Rider | None:
        return None

    async def list_all(self) -> list[Rider]:
        return []

    async def save(self, rider: Rider) -> None:
        pass


class _MemOrderRepo:
    async def get_by_id(self, order_id: UUID) -> Order | None:
        return None

    async def get_by_idempotency_key(self, key: str) -> Order | None:
        return None

    async def list_by_buyer(self, buyer_id: UUID) -> list[Order]:
        return []

    async def list_by_vendor(self, vendor_id: UUID) -> list[Order]:
        return []

    async def list_all(self) -> list[Order]:
        return []

    async def save(self, order: Order) -> None:
        pass

    async def append_event(self, event: OrderEvent) -> None:
        pass


class _MemRemitRepo:
    def __init__(self, rem: CashRemittance) -> None:
        self._r = rem

    async def list_all(self) -> list[CashRemittance]:
        return [self._r]

    async def save(self, remittance: CashRemittance) -> None:
        self._r = remittance


class _DummyDispatch:
    async def reassign_order(self, *, order_id: UUID, new_rider_id: UUID) -> object:
        return object()


def test_gini_coefficient_fairness_bounds() -> None:
    assert compute_gini([10, 10, 10, 10]) == 0.0
    assert compute_gini([0, 0, 0, 100]) > 0.7


@pytest.mark.asyncio
async def test_admin_actions_write_immutable_audit_log() -> None:
    ids = Uuid7Generator()
    now = datetime(2026, 11, 28, 10, 0, tzinfo=UTC)
    vendor = Vendor(
        id=ids.next_id(),
        owner_user_id=ids.next_id(),
        shop_name="Harbor Blooms",
        description="",
        area="East Bajac-Bajac",
        address_line="10 Rizal Ave",
        point=GeoPoint(14.835, 120.283),
    )
    rem = CashRemittance(
        id=ids.next_id(),
        rider_id=ids.next_id(),
        expected=Money.from_pesos(500),
        remitted=Money.from_pesos(500),
        variance=Money.zero(),
        status="balanced",
        reconciled_by=None,
        created_at=now,
    )
    audit_repo = _MemAuditRepo()
    svc = AdminService(
        audit_logs=audit_repo,
        configs=_MemCfgRepo(),
        flags=_MemFlagRepo(),
        vendors=_MemVendorRepo(vendor),
        products=_MemProdRepo(),
        riders=_MemRiderRepo(),
        orders=_MemOrderRepo(),
        remittances=_MemRemitRepo(rem),
        dispatch=_DummyDispatch(),  # type: ignore[arg-type]
        clock=FixedClock(now),
        ids=ids,
    )
    admin_id = ids.next_id()
    await svc.approve_vendor(actor_id=admin_id, vendor_id=vendor.id)
    await svc.publish_config_version(
        actor_id=admin_id,
        version_tag="v1.4",
        payload={"offer_timeout_seconds": 45},
    )
    await svc.reconcile_remittance(actor_id=admin_id, remittance_id=rem.id)
    assert len(audit_repo.items) == 3
    assert audit_repo.items[0].before_state == {"approval_status": "pending_review"}
    assert audit_repo.items[0].after_state == {"approval_status": "approved"}

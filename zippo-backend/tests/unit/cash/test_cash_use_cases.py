"""Unit tests for CashService (COD collection, SLA waiver, remittance, vendor payout)."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from zippo.modules.cash.application.use_cases import CashService
from zippo.modules.cash.domain.models import (
    BuyerCodStrike,
    CashRemittance,
    CodCollection,
    LedgerEntry,
    RiderCashBalance,
    VendorPayout,
)
from zippo.modules.dispatch.domain.models import DeliveryAssignment, Rider
from zippo.modules.orders.domain.models import Order, OrderEvent, PayerMode
from zippo.modules.orders.domain.state_machine import OrderStatus
from zippo.shared.domain.value_objects import GeoPoint, Money, TimeWindow
from zippo.shared.infrastructure.in_memory_bus import InMemoryEventBus
from zippo.shared.infrastructure.system_clock import FixedClock, Uuid7Generator


class _MemOrderRepo:
    def __init__(self, order: Order) -> None:
        self._items = {order.id: order}

    async def get_by_id(self, order_id: UUID) -> Order | None:
        return self._items.get(order_id)

    async def get_by_idempotency_key(self, key: str) -> Order | None:
        return None

    async def list_by_buyer(self, buyer_id: UUID) -> list[Order]:
        return []

    async def list_by_vendor(self, vendor_id: UUID) -> list[Order]:
        return [o for o in self._items.values() if o.vendor_id == vendor_id]

    async def list_all(self) -> list[Order]:
        return list(self._items.values())

    async def save(self, order: Order) -> None:
        self._items[order.id] = order

    async def append_event(self, event: OrderEvent) -> None:
        pass


class _MemRiderRepo:
    def __init__(self, rider: Rider) -> None:
        self._r = rider

    async def get_by_id(self, rider_id: UUID) -> Rider | None:
        return self._r

    async def get_by_user(self, user_id: UUID) -> Rider | None:
        return self._r if user_id == self._r.user_id else None

    async def list_all(self) -> list[Rider]:
        return [self._r]

    async def save(self, rider: Rider) -> None:
        pass


class _MemAssignRepo:
    async def get_active_for_order(self, order_id: UUID) -> DeliveryAssignment | None:
        return None

    async def list_active_for_rider(self, rider_id: UUID) -> list[DeliveryAssignment]:
        return []

    async def count_today_for_rider(self, rider_id: UUID) -> int:
        return 0

    async def save(self, assignment: DeliveryAssignment) -> None:
        pass


class _MemLedgerRepo:
    def __init__(self) -> None:
        self.entries: list[LedgerEntry] = []

    async def append_group(self, entries: list[LedgerEntry]) -> None:
        self.entries.extend(entries)

    async def list_recent(self, *, limit: int = 50) -> list[LedgerEntry]:
        return self.entries[-limit:]


class _MemBalRepo:
    def __init__(self, now: datetime) -> None:
        self._bals: dict[UUID, RiderCashBalance] = {}
        self._now = now

    async def get_or_create(self, rider_id: UUID, *, carry_cap_centavos: int) -> RiderCashBalance:
        if rider_id not in self._bals:
            self._bals[rider_id] = RiderCashBalance(
                rider_id=rider_id,
                balance=Money.zero(),
                carry_cap=Money(centavos=carry_cap_centavos),
                updated_at=self._now,
            )
        return self._bals[rider_id]

    async def save(self, balance: RiderCashBalance) -> None:
        self._bals[balance.rider_id] = balance


class _MemColRepo:
    def __init__(self) -> None:
        self._items: dict[UUID, CodCollection] = {}

    async def get_by_order(self, order_id: UUID) -> CodCollection | None:
        return self._items.get(order_id)

    async def save(self, collection: CodCollection) -> None:
        self._items[collection.order_id] = collection


class _MemRemitRepo:
    def __init__(self) -> None:
        self.items: list[CashRemittance] = []

    async def list_all(self) -> list[CashRemittance]:
        return self.items

    async def save(self, remittance: CashRemittance) -> None:
        self.items.append(remittance)


class _MemPayoutRepo:
    def __init__(self) -> None:
        self.items: list[VendorPayout] = []

    async def list_by_vendor(self, vendor_id: UUID) -> list[VendorPayout]:
        return [p for p in self.items if p.vendor_id == vendor_id]

    async def save(self, payout: VendorPayout) -> None:
        self.items.append(payout)


class _MemStrikeRepo:
    def __init__(self) -> None:
        self.items: list[BuyerCodStrike] = []

    async def count_by_buyer(self, buyer_id: UUID) -> int:
        return sum(1 for s in self.items if s.buyer_id == buyer_id)

    async def add(self, strike: BuyerCodStrike) -> None:
        self.items.append(strike)


@pytest.mark.asyncio
async def test_cod_collection_remittance_and_vendor_payout() -> None:
    ids = Uuid7Generator()
    now = datetime(2026, 11, 28, 7, 0, tzinfo=UTC)
    rider = Rider(id=ids.next_id(), user_id=ids.next_id(), full_name="Kuya Bong")
    order = Order(
        id=ids.next_id(),
        order_code="ZP-240118",
        idempotency_key="idem-c",
        buyer_id=ids.next_id(),
        vendor_id=ids.next_id(),
        product_id=ids.next_id(),
        quantity=1,
        unit_price=Money.from_pesos(500),
        delivery_fee=Money.from_pesos(60),
        service_fee=Money.from_pesos(15),
        prepay_fee=Money.zero(),
        discount=Money.zero(),
        payer_mode=PayerMode.BUYER_DROPOFF,
        window=TimeWindow(now - timedelta(hours=1), now + timedelta(minutes=30)),
        recipient_name="Alex",
        recipient_address="Olongapo",
        recipient_point=GeoPoint(14.835, 120.283),
        status=OrderStatus.DELIVERED,
    )
    ledger_repo = _MemLedgerRepo()
    svc = CashService(
        orders=_MemOrderRepo(order),
        riders=_MemRiderRepo(rider),
        assignments=_MemAssignRepo(),
        ledger=ledger_repo,
        balances=_MemBalRepo(now),
        collections=_MemColRepo(),
        remittances=_MemRemitRepo(),
        payouts=_MemPayoutRepo(),
        strikes=_MemStrikeRepo(),
        clock=FixedClock(now),
        ids=ids,
        events=InMemoryEventBus(),
    )

    col, bal = await svc.record_cod_collection(rider_user_id=rider.user_id, order_id=order.id)
    assert col.amount.pesos == 575.0
    assert bal.balance.pesos == 575.0
    assert sum(e.debit.centavos for e in ledger_repo.entries) == sum(
        e.credit.centavos for e in ledger_repo.entries
    )

    rem = await svc.submit_remittance(rider_user_id=rider.user_id, remitted_centavos=57500)
    assert rem.status == "balanced"
    assert rem.variance.centavos == 0

    payout = await svc.generate_vendor_payout(vendor_id=order.vendor_id, period_label="Nov 24-30")
    assert payout.gross.pesos == 500.0
    assert payout.commission.pesos == 60.0  # 12% of 500
    assert payout.net.pesos == 440.0

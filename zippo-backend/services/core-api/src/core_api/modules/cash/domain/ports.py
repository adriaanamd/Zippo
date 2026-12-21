"""Cash & Settlement outbound repository ports."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from core_api.modules.cash.domain.models import (
    BuyerCodStrike,
    CashRemittance,
    CodCollection,
    LedgerEntry,
    RiderCashBalance,
    VendorPayout,
)


class LedgerRepository(Protocol):
    async def append_group(self, entries: list[LedgerEntry]) -> None: ...

    async def list_recent(self, *, limit: int = 50) -> list[LedgerEntry]: ...


class RiderCashBalanceRepository(Protocol):
    async def get_or_create(
        self, rider_id: UUID, *, carry_cap_centavos: int
    ) -> RiderCashBalance: ...

    async def save(self, balance: RiderCashBalance) -> None: ...


class CodCollectionRepository(Protocol):
    async def get_by_order(self, order_id: UUID) -> CodCollection | None: ...

    async def save(self, collection: CodCollection) -> None: ...


class CashRemittanceRepository(Protocol):
    async def list_all(self) -> list[CashRemittance]: ...

    async def save(self, remittance: CashRemittance) -> None: ...


class VendorPayoutRepository(Protocol):
    async def get_by_id(self, payout_id: UUID) -> VendorPayout | None: ...

    async def list_all(self) -> list[VendorPayout]: ...

    async def list_by_vendor(self, vendor_id: UUID) -> list[VendorPayout]: ...

    async def save(self, payout: VendorPayout) -> None: ...


class BuyerStrikeRepository(Protocol):
    async def count_by_buyer(self, buyer_id: UUID) -> int: ...

    async def add(self, strike: BuyerCodStrike) -> None: ...

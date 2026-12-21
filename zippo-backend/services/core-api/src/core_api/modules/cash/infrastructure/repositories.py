"""SQLAlchemy repository adapters for double-entry ledger and COD cash balances."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core_api.modules.cash.domain.models import (
    BuyerCodStrike,
    CashRemittance,
    CodCollection,
    LedgerEntry,
    RiderCashBalance,
    VendorPayout,
)
from core_api.modules.cash.infrastructure.models import (
    BuyerCodStrikeORM,
    CashRemittanceORM,
    CodCollectionORM,
    LedgerAccountORM,
    LedgerEntryORM,
    RiderCashBalanceORM,
    VendorPayoutORM,
)
from zippo_shared.domain.value_objects import Money, uuid7


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


class SqlAlchemyLedgerRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _ensure_account_id(self, code: str) -> UUID:
        stmt = select(LedgerAccountORM).where(LedgerAccountORM.code == code)
        acc = (await self._session.execute(stmt)).scalar_one_or_none()
        if acc is None:
            acc = LedgerAccountORM(
                id=uuid7(),
                code=code,
                name=code.replace("_", " ").title(),
                account_type="clearing",
            )
            self._session.add(acc)
            await self._session.flush()
        return acc.id

    async def append_group(self, entries: list[LedgerEntry]) -> None:
        code_map: dict[str, UUID] = {}
        for entry in entries:
            if entry.account_code not in code_map:
                code_map[entry.account_code] = await self._ensure_account_id(entry.account_code)
            self._session.add(
                LedgerEntryORM(
                    id=entry.id,
                    transaction_group_id=entry.transaction_group_id,
                    account_id=code_map[entry.account_code],
                    order_id=entry.order_id,
                    debit_centavos=entry.debit.centavos,
                    credit_centavos=entry.credit.centavos,
                    memo=entry.memo,
                    created_at=entry.created_at,
                )
            )
        await self._session.flush()

    async def list_recent(self, *, limit: int = 50) -> list[LedgerEntry]:
        stmt = (
            select(LedgerEntryORM, LedgerAccountORM.code)
            .join(LedgerAccountORM, LedgerAccountORM.id == LedgerEntryORM.account_id)
            .order_by(LedgerEntryORM.created_at.desc())
            .limit(limit)
        )
        rows = (await self._session.execute(stmt)).all()
        return [
            LedgerEntry(
                id=r.id,
                transaction_group_id=r.transaction_group_id,
                account_code=code,
                order_id=r.order_id,
                debit=Money(centavos=r.debit_centavos),
                credit=Money(centavos=r.credit_centavos),
                memo=r.memo,
                created_at=_utc(r.created_at),
            )
            for r, code in rows
        ]


class SqlAlchemyRiderCashBalanceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_or_create(
        self, rider_id: UUID, *, carry_cap_centavos: int
    ) -> RiderCashBalance:
        row = await self._session.get(RiderCashBalanceORM, rider_id)
        if row is None:
            now = datetime.now(UTC)
            row = RiderCashBalanceORM(
                rider_id=rider_id,
                balance_centavos=0,
                carry_cap_centavos=carry_cap_centavos,
                updated_at=now,
            )
            self._session.add(row)
            await self._session.flush()
        return RiderCashBalance(
            rider_id=row.rider_id,
            balance=Money(centavos=row.balance_centavos),
            carry_cap=Money(centavos=row.carry_cap_centavos),
            updated_at=_utc(row.updated_at),
        )

    async def save(self, balance: RiderCashBalance) -> None:
        row = await self._session.get(RiderCashBalanceORM, balance.rider_id)
        if row is None:
            self._session.add(
                RiderCashBalanceORM(
                    rider_id=balance.rider_id,
                    balance_centavos=balance.balance.centavos,
                    carry_cap_centavos=balance.carry_cap.centavos,
                    updated_at=balance.updated_at,
                )
            )
        else:
            row.balance_centavos = balance.balance.centavos
            row.carry_cap_centavos = balance.carry_cap.centavos
            row.updated_at = balance.updated_at
        await self._session.flush()


class SqlAlchemyCodCollectionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_order(self, order_id: UUID) -> CodCollection | None:
        stmt = select(CodCollectionORM).where(CodCollectionORM.order_id == order_id)
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None
        return CodCollection(
            id=row.id,
            order_id=row.order_id,
            rider_id=row.rider_id,
            amount=Money(centavos=row.amount_centavos),
            fee_waived=row.fee_waived,
            collected_at=_utc(row.collected_at),
        )

    async def save(self, collection: CodCollection) -> None:
        self._session.add(
            CodCollectionORM(
                id=collection.id,
                order_id=collection.order_id,
                rider_id=collection.rider_id,
                amount_centavos=collection.amount.centavos,
                fee_waived=collection.fee_waived,
                collected_at=collection.collected_at,
            )
        )
        await self._session.flush()


class SqlAlchemyCashRemittanceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_all(self) -> list[CashRemittance]:
        stmt = select(CashRemittanceORM).order_by(CashRemittanceORM.created_at.desc())
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            CashRemittance(
                id=r.id,
                rider_id=r.rider_id,
                expected=Money(centavos=r.expected_centavos),
                remitted=Money(centavos=r.remitted_centavos),
                variance=Money(centavos=r.variance_centavos),
                status=r.status,
                reconciled_by=r.reconciled_by,
                created_at=_utc(r.created_at),
            )
            for r in rows
        ]

    async def save(self, remittance: CashRemittance) -> None:
        row = await self._session.get(CashRemittanceORM, remittance.id)
        if row is None:
            self._session.add(
                CashRemittanceORM(
                    id=remittance.id,
                    rider_id=remittance.rider_id,
                    expected_centavos=remittance.expected.centavos,
                    remitted_centavos=remittance.remitted.centavos,
                    variance_centavos=remittance.variance.centavos,
                    reconciled_by=remittance.reconciled_by,
                    status=remittance.status,
                    created_at=remittance.created_at,
                )
            )
        else:
            row.status = remittance.status
            row.reconciled_by = remittance.reconciled_by
        await self._session.flush()


class SqlAlchemyVendorPayoutRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, payout_id: UUID) -> VendorPayout | None:
        row = await self._session.get(VendorPayoutORM, payout_id)
        return self._to_domain(row) if row else None

    async def list_all(self) -> list[VendorPayout]:
        stmt = select(VendorPayoutORM).order_by(VendorPayoutORM.created_at.desc())
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def list_by_vendor(self, vendor_id: UUID) -> list[VendorPayout]:
        stmt = (
            select(VendorPayoutORM)
            .where(VendorPayoutORM.vendor_id == vendor_id)
            .order_by(VendorPayoutORM.created_at.desc())
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def save(self, payout: VendorPayout) -> None:
        row = await self._session.get(VendorPayoutORM, payout.id)
        if row is None:
            self._session.add(
                VendorPayoutORM(
                    id=payout.id,
                    vendor_id=payout.vendor_id,
                    period_label=payout.period_label,
                    gross_centavos=payout.gross.centavos,
                    commission_centavos=payout.commission.centavos,
                    net_centavos=payout.net.centavos,
                    status=payout.status,
                    paid_at=payout.paid_at,
                    transfer_reference=payout.transfer_reference,
                    paid_by=payout.paid_by,
                    created_at=payout.created_at,
                )
            )
        else:
            row.status = payout.status
            row.paid_at = payout.paid_at
            row.transfer_reference = payout.transfer_reference
            row.paid_by = payout.paid_by
        await self._session.flush()

    @staticmethod
    def _to_domain(r: VendorPayoutORM) -> VendorPayout:
        return VendorPayout(
            id=r.id,
            vendor_id=r.vendor_id,
            period_label=r.period_label,
            gross=Money(centavos=r.gross_centavos),
            commission=Money(centavos=r.commission_centavos),
            net=Money(centavos=r.net_centavos),
            status=r.status,
            paid_at=_utc(r.paid_at) if r.paid_at else None,
            transfer_reference=r.transfer_reference,
            paid_by=r.paid_by,
            created_at=_utc(r.created_at),
        )


class SqlAlchemyBuyerStrikeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def count_by_buyer(self, buyer_id: UUID) -> int:
        stmt = select(func.count(BuyerCodStrikeORM.id)).where(
            BuyerCodStrikeORM.buyer_id == buyer_id
        )
        return int((await self._session.execute(stmt)).scalar_one())

    async def add(self, strike: BuyerCodStrike) -> None:
        self._session.add(
            BuyerCodStrikeORM(
                id=strike.id,
                buyer_id=strike.buyer_id,
                order_id=strike.order_id,
                reason=strike.reason,
                created_at=strike.created_at,
            )
        )
        await self._session.flush()

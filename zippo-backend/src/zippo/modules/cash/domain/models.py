"""Double-entry ledger, rider COD balances, remittances, payouts, and buyer strikes (PRD 7.5)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from zippo.shared.domain.exceptions import (
    ConflictError,
    ForbiddenError,
    InvariantViolationError,
    ValidationError,
)
from zippo.shared.domain.value_objects import Money, uuid7


class LedgerAccountType(StrEnum):
    ASSET = "asset"
    LIABILITY = "liability"
    REVENUE = "revenue"
    CLEARING = "clearing"


@dataclass(frozen=True, slots=True)
class LedgerAccount:
    id: UUID
    code: str
    name: str
    account_type: LedgerAccountType


@dataclass(frozen=True, slots=True)
class LedgerEntry:
    id: UUID
    transaction_group_id: UUID
    account_code: str
    order_id: UUID | None
    debit: Money
    credit: Money
    memo: str
    created_at: datetime

    def __post_init__(self) -> None:
        if (self.debit.centavos > 0 and self.credit.centavos > 0) or (
            self.debit.centavos == 0 and self.credit.centavos == 0
        ):
            raise ValidationError("Each ledger entry must have strictly positive debit OR credit")


class BalancedTransactionBuilder:
    """Enforces PRD 9.4 invariant: double-entry ledger postings always balance to zero."""

    @staticmethod
    def build_group(
        *,
        postings: list[tuple[str, Money, Money, str]],
        order_id: UUID | None,
        now: datetime,
    ) -> list[LedgerEntry]:
        group_id = uuid7()
        entries = [
            LedgerEntry(
                id=uuid7(),
                transaction_group_id=group_id,
                account_code=account_code,
                order_id=order_id,
                debit=debit,
                credit=credit,
                memo=memo,
                created_at=now,
            )
            for account_code, debit, credit, memo in postings
        ]
        total_debit = sum(e.debit.centavos for e in entries)
        total_credit = sum(e.credit.centavos for e in entries)
        if total_debit != total_credit:
            raise InvariantViolationError(
                "Unbalanced double-entry ledger transaction",
                details={"debit": total_debit, "credit": total_credit},
            )
        return entries


@dataclass
class RiderCashBalance:
    """Tracks live cash carried by a rider against the carry cap (PRD FR-PAY-06)."""

    rider_id: UUID
    balance: Money
    carry_cap: Money
    updated_at: datetime

    @property
    def exceeds_carry_cap(self) -> bool:
        return self.balance >= self.carry_cap

    def record_collection(self, amount: Money, now: datetime) -> None:
        if amount.centavos < 0:
            raise ValidationError("Collected cash cannot be negative")
        self.balance = self.balance + amount
        self.updated_at = now

    def clear_remittance(self, amount: Money, now: datetime) -> None:
        if amount > self.balance:
            raise ConflictError("Remittance exceeds current rider cash balance")
        self.balance = self.balance - amount
        self.updated_at = now


@dataclass(frozen=True, slots=True)
class CodCollection:
    id: UUID
    order_id: UUID
    rider_id: UUID
    amount: Money
    fee_waived: bool
    collected_at: datetime


@dataclass
class CashRemittance:
    id: UUID
    rider_id: UUID
    expected: Money
    remitted: Money
    variance: Money
    status: str
    reconciled_by: UUID | None
    created_at: datetime


@dataclass
class VendorPayout:
    id: UUID
    vendor_id: UUID
    period_label: str
    gross: Money
    commission: Money
    net: Money
    status: str
    created_at: datetime
    paid_at: datetime | None = None
    transfer_reference: str = ""
    paid_by: UUID | None = None


@dataclass(frozen=True, slots=True)
class BuyerCodStrike:
    id: UUID
    buyer_id: UUID
    order_id: UUID
    reason: str
    created_at: datetime


def compute_buyer_cod_limit(
    *, base_cap: Money, strike_count: int, block_after_strikes: int = 3
) -> Money:
    """FR-PAY-03 / FR-PAY-05: repeated strikes reduce limit then block COD ordering."""
    if strike_count >= max(1, block_after_strikes):
        return Money.zero()
    if strike_count == 2:
        return Money(centavos=base_cap.centavos // 2)
    if strike_count == 1:
        return Money(centavos=(base_cap.centavos * 2) // 3)
    return base_cap


def assert_buyer_cod_limit(
    *,
    base_cap: Money,
    strike_count: int,
    order_total: Money,
    block_after_strikes: int = 3,
) -> None:
    limit = compute_buyer_cod_limit(
        base_cap=base_cap,
        strike_count=strike_count,
        block_after_strikes=block_after_strikes,
    )
    if limit.centavos == 0:
        raise ForbiddenError("Buyer is blocked from COD ordering due to repeated COD strikes")
    if order_total > limit:
        raise ForbiddenError(
            f"Order total exceeds buyer COD limit of PHP {limit.pesos:.2f}",
            details={"limit_centavos": limit.centavos, "strike_count": strike_count},
        )

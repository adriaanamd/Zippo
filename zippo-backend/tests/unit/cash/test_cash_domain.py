"""Unit tests for double-entry ledger invariant, rider cash cap, and buyer COD strikes."""

from datetime import UTC, datetime

import pytest

from core_api.modules.cash.domain.models import (
    BalancedTransactionBuilder,
    RiderCashBalance,
    assert_buyer_cod_limit,
)
from zippo_shared.domain.exceptions import ForbiddenError, InvariantViolationError
from zippo_shared.domain.value_objects import Money, uuid7


def test_ledger_rejects_unbalanced_entries() -> None:
    now = datetime.now(UTC)
    with pytest.raises(InvariantViolationError):
        BalancedTransactionBuilder.build_group(
            postings=[
                ("rider_cash", Money.from_pesos(555), Money.zero(), "Cash collected"),
                ("cod_clearing", Money.zero(), Money.from_pesos(500), "Short credit"),
            ],
            order_id=uuid7(),
            now=now,
        )

    entries = BalancedTransactionBuilder.build_group(
        postings=[
            ("rider_cash", Money.from_pesos(555), Money.zero(), "Cash collected"),
            ("vendor_payable", Money.zero(), Money.from_pesos(422), "Vendor share"),
            ("zippo_revenue", Money.zero(), Money.from_pesos(133), "Commission + fees"),
        ],
        order_id=uuid7(),
        now=now,
    )
    assert sum(e.debit.centavos for e in entries) == sum(e.credit.centavos for e in entries)


def test_rider_carry_cap_and_buyer_strike_limits() -> None:
    now = datetime.now(UTC)
    bal = RiderCashBalance(
        rider_id=uuid7(),
        balance=Money.from_pesos(4500),
        carry_cap=Money.from_pesos(5000),
        updated_at=now,
    )
    assert not bal.exceeds_carry_cap
    bal.record_collection(Money.from_pesos(600), now)
    assert bal.exceeds_carry_cap

    base_cap = Money.from_pesos(1500)
    assert_buyer_cod_limit(
        base_cap=base_cap, strike_count=1, order_total=Money.from_pesos(1000)
    )
    with pytest.raises(ForbiddenError):
        assert_buyer_cod_limit(
            base_cap=base_cap, strike_count=1, order_total=Money.from_pesos(1200)
        )
    with pytest.raises(ForbiddenError):
        assert_buyer_cod_limit(
            base_cap=base_cap, strike_count=3, order_total=Money.from_pesos(100)
        )

"""Unit tests for Order state machine, gift message, proof of delivery, and address masking."""

from datetime import UTC, datetime, timedelta

import pytest

from zippo.modules.orders.domain.models import Order, PayerMode
from zippo.modules.orders.domain.state_machine import OrderStatus
from zippo.shared.domain.exceptions import (
    BudgetViolationError,
    InvalidStateTransitionError,
    ValidationError,
)
from zippo.shared.domain.value_objects import GeoPoint, Money, TimeWindow, uuid7


def _sample_order(*, is_surprise: bool = False) -> Order:
    now = datetime(2026, 11, 28, 6, 0, tzinfo=UTC)
    return Order(
        id=uuid7(),
        order_code="ZP-240118",
        idempotency_key="idem-1",
        buyer_id=uuid7(),
        vendor_id=uuid7(),
        product_id=uuid7(),
        quantity=1,
        unit_price=Money.from_pesos(480),
        delivery_fee=Money.from_pesos(60),
        service_fee=Money.from_pesos(15),
        prepay_fee=Money.zero(),
        discount=Money.zero(),
        payer_mode=PayerMode.BUYER_DROPOFF,
        window=TimeWindow(now + timedelta(hours=2), now + timedelta(hours=3)),
        recipient_name="Alex Rivera",
        recipient_address="18 Rizal Ave, East Bajac-Bajac",
        recipient_point=GeoPoint(14.835, 120.283),
        is_surprise=is_surprise,
        gift_message="Happy birthday!",
        budget_max=Money.from_pesos(500),
    )


def test_order_totals_budget_and_state_transitions() -> None:
    now = datetime(2026, 11, 28, 6, 0, tzinfo=UTC)
    order = _sample_order()
    assert order.total.pesos == 555.0

    with pytest.raises(InvalidStateTransitionError):
        order.transition(OrderStatus.DELIVERED, actor_id=None, now=now)

    order.transition(OrderStatus.ACCEPTED, actor_id=None, now=now)
    _, strike = order.cancel(actor_id=order.buyer_id, now=now, reason="Changed mind")
    assert strike is True


def test_order_rejects_budget_violation_and_long_gift_message() -> None:
    now = datetime(2026, 11, 28, 6, 0, tzinfo=UTC)
    with pytest.raises(BudgetViolationError):
        Order(
            id=uuid7(),
            order_code="ZP-BAD",
            idempotency_key="idem-bad",
            buyer_id=uuid7(),
            vendor_id=uuid7(),
            product_id=uuid7(),
            quantity=1,
            unit_price=Money.from_pesos(700),
            delivery_fee=Money.from_pesos(60),
            service_fee=Money.from_pesos(15),
            prepay_fee=Money.zero(),
            discount=Money.zero(),
            payer_mode=PayerMode.BUYER_DROPOFF,
            window=TimeWindow(now + timedelta(hours=2), now + timedelta(hours=3)),
            recipient_name="Alex",
            recipient_address="Olongapo",
            recipient_point=GeoPoint(14.835, 120.283),
            budget_max=Money.from_pesos(500),
        )

    with pytest.raises(ValidationError):
        Order(
            id=uuid7(),
            order_code="ZP-LONG",
            idempotency_key="idem-long",
            buyer_id=uuid7(),
            vendor_id=uuid7(),
            product_id=uuid7(),
            quantity=1,
            unit_price=Money.from_pesos(400),
            delivery_fee=Money.from_pesos(60),
            service_fee=Money.from_pesos(15),
            prepay_fee=Money.zero(),
            discount=Money.zero(),
            payer_mode=PayerMode.BUYER_DROPOFF,
            window=TimeWindow(now + timedelta(hours=2), now + timedelta(hours=3)),
            recipient_name="Alex",
            recipient_address="Olongapo",
            recipient_point=GeoPoint(14.835, 120.283),
            gift_message="x" * 301,
        )


def test_delivery_proof_surprise_suppresses_code_and_masks_address() -> None:
    now = datetime(2026, 11, 28, 6, 0, tzinfo=UTC)
    order = _sample_order(is_surprise=True)
    proof = order.build_delivery_proof(
        rider_id=uuid7(),
        photo_url="https://s3.zippo.ph/pod/1.jpg",
        recipient_code=None,
        now=now,
    )
    assert proof.recipient_code is None
    assert "masked" in order.visible_address_for_role(
        is_assigned_active_rider=True, is_admin=False
    )

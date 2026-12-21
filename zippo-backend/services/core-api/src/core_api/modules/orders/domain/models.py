"""Order aggregate root, gift message, delivery proof, and immutable event log."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from core_api.modules.orders.domain.state_machine import (
    POST_ACCEPTANCE_CANCELLABLE,
    OrderStatus,
    assert_transition,
)
from zippo_shared.domain.exceptions import BudgetViolationError, ValidationError
from zippo_shared.domain.value_objects import GeoPoint, Money, TimeWindow, uuid7


class PayerMode(StrEnum):
    """FR-PAY-04: who hands over cash at the door."""

    BUYER_DROPOFF = "buyer_dropoff"
    BUYER_PREPAY = "buyer_prepay"
    RECIPIENT = "recipient"


@dataclass(frozen=True, slots=True)
class OrderEvent:
    id: UUID
    order_id: UUID
    from_status: OrderStatus | None
    to_status: OrderStatus
    actor_id: UUID | None
    reason: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class DeliveryProof:
    id: UUID
    order_id: UUID
    rider_id: UUID
    photo_url: str
    recipient_code: str | None
    delivered_at: datetime


@dataclass
class Order:
    """COD Gift Order aggregate root enforcing budget, gift card, and state invariants."""

    id: UUID
    order_code: str
    idempotency_key: str
    buyer_id: UUID
    vendor_id: UUID
    product_id: UUID
    quantity: int
    unit_price: Money
    delivery_fee: Money
    service_fee: Money
    prepay_fee: Money
    discount: Money
    payer_mode: PayerMode
    window: TimeWindow
    recipient_name: str
    recipient_address: str
    recipient_point: GeoPoint
    prepay_address: str = ""
    prepay_point: GeoPoint | None = None
    delivery_notes: str = ""
    is_surprise: bool = False
    hide_sender_name: bool = False
    gift_message: str = ""
    expected_recipient_code: str | None = None
    budget_max: Money | None = None
    status: OrderStatus = OrderStatus.AWAITING_VENDOR
    events: list[OrderEvent] = field(default_factory=list)
    created_at: datetime | None = None
    vendor_accept_deadline: datetime | None = None
    vendor_delay_minutes: int = 0
    vendor_delay_reason: str = ""
    payout_id: UUID | None = None
    gift_request_id: UUID | None = None

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValidationError("Order quantity must be positive")
        if len(self.gift_message) > 300:
            # PRD FR-BUY-05: Gift message card max 300 chars
            raise ValidationError("Gift message cannot exceed 300 characters")
        if self.budget_max is not None and self.unit_price > self.budget_max:
            raise BudgetViolationError(
                "Order item price exceeds buyer budget",
                details={
                    "unit_price": self.unit_price.centavos,
                    "budget_max": self.budget_max.centavos,
                },
            )

    @property
    def subtotal(self) -> Money:
        return self.unit_price * self.quantity

    @property
    def total(self) -> Money:
        raw = self.subtotal + self.delivery_fee + self.service_fee + self.prepay_fee - self.discount
        return raw if raw.centavos >= 0 else Money.zero()

    def transition(
        self,
        target: OrderStatus,
        *,
        actor_id: UUID | None,
        now: datetime,
        reason: str = "",
    ) -> OrderEvent:
        assert_transition(self.status, target)
        prev = self.status
        self.status = target
        event = OrderEvent(
            id=uuid7(),
            order_id=self.id,
            from_status=prev,
            to_status=target,
            actor_id=actor_id,
            reason=reason,
            created_at=now,
        )
        self.events.append(event)
        return event

    def cancel(
        self, *, actor_id: UUID | None, now: datetime, reason: str
    ) -> tuple[OrderEvent, bool]:
        """Cancel order and return (event, counts_as_buyer_strike)."""
        strike = self.status in POST_ACCEPTANCE_CANCELLABLE
        event = self.transition(OrderStatus.CANCELLED, actor_id=actor_id, now=now, reason=reason)
        return event, strike

    def build_delivery_proof(
        self,
        *,
        rider_id: UUID,
        photo_url: str,
        recipient_code: str | None,
        now: datetime,
    ) -> DeliveryProof:
        """PRD FR-DEL-01: photo + 4-digit recipient code (suppressed for surprise gifts)."""
        if not photo_url.strip():
            raise ValidationError("Proof-of-delivery photo URL is required")
        if not self.is_surprise:
            if not recipient_code or len(recipient_code) != 4 or not recipient_code.isdigit():
                raise ValidationError("A 4-digit numeric recipient code is required")
            if self.expected_recipient_code and recipient_code != self.expected_recipient_code:
                raise ValidationError("Recipient confirmation code does not match")
            stored_code: str | None = recipient_code
        else:
            stored_code = None

        return DeliveryProof(
            id=uuid7(),
            order_id=self.id,
            rider_id=rider_id,
            photo_url=photo_url.strip(),
            recipient_code=stored_code,
            delivered_at=now,
        )

    def visible_address_for_role(self, *, is_assigned_active_rider: bool, is_admin: bool) -> str:
        """PRD 10 Location privacy: exact address visible only to assigned rider while active."""
        if is_admin:
            return self.recipient_address
        active_statuses = {
            OrderStatus.RIDER_ASSIGNED,
            OrderStatus.PICKED_UP,
        }
        if is_assigned_active_rider and self.status in active_statuses:
            return self.recipient_address
        return "Olongapo City (masked for recipient privacy)"

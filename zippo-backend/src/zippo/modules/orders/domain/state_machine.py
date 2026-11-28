"""Server-side Order state machine and transition guard table (PRD 7.5)."""

from __future__ import annotations

from enum import StrEnum

from zippo.shared.domain.exceptions import InvalidStateTransitionError


class OrderStatus(StrEnum):
    DRAFT = "draft"
    PENDING_CONFIRMATION = "pending_confirmation"
    AWAITING_VENDOR = "awaiting_vendor"
    ACCEPTED = "accepted"
    PREPARING = "preparing"
    READY = "ready"
    RIDER_ASSIGNED = "rider_assigned"
    PICKED_UP = "picked_up"
    DELIVERED = "delivered"
    CASH_COLLECTED = "cash_collected"
    CASH_REMITTED = "cash_remitted"
    CANCELLED = "cancelled"
    REFUSED_AT_DOOR = "refused_at_door"
    FAILED_DELIVERY = "failed_delivery"
    NEEDS_DISPATCH = "needs_dispatch"


ALLOWED_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.DRAFT: {
        OrderStatus.PENDING_CONFIRMATION,
        OrderStatus.AWAITING_VENDOR,
        OrderStatus.CANCELLED,
    },
    OrderStatus.PENDING_CONFIRMATION: {
        OrderStatus.AWAITING_VENDOR,
        OrderStatus.CANCELLED,
    },
    OrderStatus.AWAITING_VENDOR: {
        OrderStatus.ACCEPTED,
        OrderStatus.CANCELLED,
    },
    OrderStatus.ACCEPTED: {
        OrderStatus.PREPARING,
        OrderStatus.CANCELLED,
    },
    OrderStatus.PREPARING: {
        OrderStatus.READY,
        OrderStatus.NEEDS_DISPATCH,
        OrderStatus.CANCELLED,
    },
    OrderStatus.READY: {
        OrderStatus.RIDER_ASSIGNED,
        OrderStatus.NEEDS_DISPATCH,
        OrderStatus.CANCELLED,
    },
    OrderStatus.NEEDS_DISPATCH: {
        OrderStatus.RIDER_ASSIGNED,
        OrderStatus.CANCELLED,
    },
    OrderStatus.RIDER_ASSIGNED: {
        OrderStatus.PICKED_UP,
        OrderStatus.NEEDS_DISPATCH,
        OrderStatus.CANCELLED,
    },
    OrderStatus.PICKED_UP: {
        OrderStatus.DELIVERED,
        OrderStatus.REFUSED_AT_DOOR,
        OrderStatus.FAILED_DELIVERY,
    },
    OrderStatus.DELIVERED: {
        OrderStatus.CASH_COLLECTED,
    },
    OrderStatus.CASH_COLLECTED: {
        OrderStatus.CASH_REMITTED,
    },
    OrderStatus.CASH_REMITTED: set(),
    OrderStatus.CANCELLED: set(),
    OrderStatus.REFUSED_AT_DOOR: set(),
    OrderStatus.FAILED_DELIVERY: {
        OrderStatus.RIDER_ASSIGNED,
        OrderStatus.CANCELLED,
    },
}

POST_ACCEPTANCE_CANCELLABLE = {
    OrderStatus.ACCEPTED,
    OrderStatus.PREPARING,
    OrderStatus.READY,
    OrderStatus.RIDER_ASSIGNED,
    OrderStatus.NEEDS_DISPATCH,
}


def assert_transition(current: OrderStatus, target: OrderStatus) -> None:
    """Enforce server-side order transition rules."""
    allowed = ALLOWED_TRANSITIONS.get(current, set())
    if target not in allowed:
        raise InvalidStateTransitionError(
            f"Cannot transition order from '{current.value}' to '{target.value}'",
            details={"from": current.value, "to": target.value},
        )

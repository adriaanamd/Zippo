"""Orders application use cases: idempotent COD creation, vendor/rider fulfillment (PRD 7.5)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID
from zoneinfo import ZoneInfo

from core_api.modules.catalog.domain.models import VendorApprovalStatus
from core_api.modules.catalog.domain.ports import ProductRepository, VendorRepository
from core_api.modules.identity.domain.ports import UserRepository
from core_api.modules.orders.domain.models import DeliveryProof, Order, OrderEvent, PayerMode
from core_api.modules.orders.domain.ports import DeliveryProofRepository, OrderRepository
from core_api.modules.orders.domain.state_machine import OrderStatus
from zippo_shared.application.events import DomainEvent
from zippo_shared.application.ports import Clock, EventPublisher, IdGenerator
from zippo_shared.domain.contracts import DeliveryAssignmentDTO, RiderSummaryDTO
from zippo_shared.domain.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from zippo_shared.domain.value_objects import GeoPoint, Money, TimeWindow, uuid7


class RiderRepository(Protocol):
    async def get_by_id(self, rider_id: UUID) -> RiderSummaryDTO | None: ...

    async def get_by_user(self, user_id: UUID) -> RiderSummaryDTO | None: ...


class DeliveryAssignmentRepository(Protocol):
    async def get_active_for_order(self, order_id: UUID) -> DeliveryAssignmentDTO | None: ...

    async def save(self, assignment: DeliveryAssignmentDTO) -> None: ...


class CodRiskChecker(Protocol):
    """Outbound port querying the cash/risk module for buyer COD limit & blocklist."""

    async def assert_buyer_eligible(self, *, buyer_id: UUID, order_total_centavos: int) -> None: ...


class BuyerStrikeRecorder(Protocol):
    """Outbound port recording buyer COD strikes on refusal/no-cash (FR-DEL-03)."""

    async def record_buyer_strike(
        self, *, buyer_id: UUID, order_id: UUID, reason: str
    ) -> object: ...


class PrepayCashLookup(Protocol):
    """Outbound port checking whether pre-pickup cash was already collected for an order."""

    async def has_collected_cash(self, order_id: UUID) -> bool: ...


class ReadyOrderDispatcher(Protocol):
    """Outbound port triggering M3 auto-dispatch when an order becomes READY."""

    async def dispatch_ready_order(self, order_id: UUID) -> None: ...


class VendorAlertPort(Protocol):
    """Outbound port sending vendor new-order escalation and buyer delay alerts."""

    async def send_new_order_alert(self, *, vendor_owner_id: UUID, order_id: UUID) -> None: ...

    async def send_delay_alert(
        self,
        *,
        buyer_id: UUID,
        order_id: UUID,
        order_code: str,
        delay_minutes: int,
        reason: str,
        late_risk: bool,
    ) -> None: ...


class DefaultCodRiskChecker:
    """Default permissive COD checker capped at PHP 1,500 when no strike repo is wired."""

    def __init__(self, max_centavos: int = 150_000) -> None:
        self._max = max_centavos

    async def assert_buyer_eligible(self, *, buyer_id: UUID, order_total_centavos: int) -> None:
        if order_total_centavos > self._max:
            raise ForbiddenError(
                f"Order total exceeds buyer COD limit of PHP {self._max / 100:.2f}"
            )


class OrderService:
    """Application service managing order creation, state transitions, and privacy views."""

    def __init__(
        self,
        *,
        orders: OrderRepository,
        proofs: DeliveryProofRepository,
        users: UserRepository,
        vendors: VendorRepository,
        products: ProductRepository,
        riders: RiderRepository,
        assignments: DeliveryAssignmentRepository,
        cod_risk: CodRiskChecker,
        clock: Clock,
        ids: IdGenerator,
        events: EventPublisher,
        strike_recorder: BuyerStrikeRecorder | None = None,
        prepay_lookup: PrepayCashLookup | None = None,
        ready_dispatcher: ReadyOrderDispatcher | None = None,
        vendor_alerts: VendorAlertPort | None = None,
        service_fee_centavos: int = 1500,
        prepay_fee_centavos: int = 3500,
        vendor_accept_timeout_seconds: int = 300,
    ) -> None:
        self._orders = orders
        self._proofs = proofs
        self._users = users
        self._vendors = vendors
        self._products = products
        self._riders = riders
        self._assignments = assignments
        self._cod_risk = cod_risk
        self._strike_recorder = strike_recorder
        self._prepay_lookup = prepay_lookup
        self._ready_dispatcher = ready_dispatcher
        self._vendor_alerts = vendor_alerts
        self._clock = clock
        self._ids = ids
        self._events = events
        self._service_fee = Money(centavos=service_fee_centavos)
        self._prepay_fee = Money(centavos=prepay_fee_centavos)
        self._vendor_accept_timeout_seconds = vendor_accept_timeout_seconds

    async def place_cod_order(
        self,
        *,
        buyer_id: UUID,
        idempotency_key: str,
        product_id: UUID,
        quantity: int,
        payer_mode: PayerMode,
        delivery_fee_centavos: int,
        window_start: datetime,
        window_end: datetime,
        recipient_name: str,
        recipient_address: str,
        recipient_lat: float,
        recipient_lng: float,
        prepay_address: str = "",
        prepay_lat: float | None = None,
        prepay_lng: float | None = None,
        delivery_notes: str = "",
        is_surprise: bool = False,
        hide_sender_name: bool = False,
        gift_message: str = "",
        expected_recipient_code: str | None = None,
        budget_max_centavos: int | None = None,
        recipient_accepted_cod: bool = False,
        gift_request_id: UUID | None = None,
    ) -> Order:
        # FR-ORD-01: idempotent order creation
        existing = await self._orders.get_by_idempotency_key(idempotency_key)
        if existing is not None:
            return existing

        buyer = await self._users.get_by_id(buyer_id)
        if buyer is None:
            raise NotFoundError("Buyer account not found")
        # FR-AUTH-01 / FR-PAY-05: verified phone required before first COD order
        buyer.require_verified_phone_for_cod()

        if payer_mode == PayerMode.RECIPIENT and not recipient_accepted_cod:
            # FR-PAY-04(c): recipient pays only if recipient accepted pay-on-receipt first
            raise ValidationError("Recipient-pays mode requires prior recipient acceptance")

        product = await self._products.get_by_id(product_id)
        if product is None:
            raise NotFoundError("Product not found")
        vendor = await self._vendors.get_by_id(product.vendor_id)
        if vendor is None:
            raise NotFoundError("Vendor not found")
        if vendor.approval_status != VendorApprovalStatus.APPROVED:
            raise ConflictError("Vendor is not approved to accept orders")
        if not vendor.is_open:
            raise ConflictError("Vendor store is currently paused")
        local_start = (
            window_start.astimezone(ZoneInfo("Asia/Manila"))
            if window_start.tzinfo is not None
            else window_start
        )
        if not vendor.is_open_for_window(local_start):
            raise ConflictError("Vendor is closed during the requested delivery window")
        target_hour = window_start.replace(minute=0, second=0, microsecond=0)
        existing_vendor_orders = await self._orders.list_by_vendor(vendor.id)
        same_hour_count = sum(
            1
            for o in existing_vendor_orders
            if o.status != OrderStatus.CANCELLED
            and o.window.start.replace(minute=0, second=0, microsecond=0) == target_hour
        )
        if same_hour_count >= vendor.hourly_capacity:
            raise ConflictError("Vendor has reached hourly order capacity for this window")

        if expected_recipient_code is not None and not is_surprise:
            cleaned_pin = expected_recipient_code.strip()
            if len(cleaned_pin) != 4 or not cleaned_pin.isdigit():
                raise ValidationError("Recipient confirmation PIN must be 4 digits")
        else:
            cleaned_pin = None

        prepay_point = (
            GeoPoint(lat=prepay_lat, lng=prepay_lng)
            if prepay_lat is not None and prepay_lng is not None
            else None
        )
        prepay_fee = self._prepay_fee if payer_mode == PayerMode.BUYER_PREPAY else Money.zero()
        order_id = self._ids.next_id()
        now = self._clock.now()
        order = Order(
            id=order_id,
            order_code=f"ZP-{str(order_id.int)[-6:]}",
            idempotency_key=idempotency_key,
            buyer_id=buyer_id,
            vendor_id=vendor.id,
            product_id=product.id,
            quantity=quantity,
            unit_price=product.price,
            delivery_fee=Money(centavos=delivery_fee_centavos),
            service_fee=self._service_fee,
            prepay_fee=prepay_fee,
            discount=Money.zero(),
            payer_mode=payer_mode,
            window=TimeWindow(start=window_start, end=window_end),
            recipient_name=recipient_name.strip(),
            recipient_address=recipient_address.strip(),
            recipient_point=GeoPoint(lat=recipient_lat, lng=recipient_lng),
            prepay_address=prepay_address.strip(),
            prepay_point=prepay_point,
            delivery_notes=delivery_notes.strip(),
            is_surprise=is_surprise,
            hide_sender_name=hide_sender_name,
            gift_message=gift_message.strip(),
            expected_recipient_code=cleaned_pin,
            budget_max=Money(centavos=budget_max_centavos) if budget_max_centavos else None,
            status=OrderStatus.AWAITING_VENDOR,
            created_at=now,
            vendor_accept_deadline=now + timedelta(seconds=self._vendor_accept_timeout_seconds),
            gift_request_id=gift_request_id,
        )

        await self._cod_risk.assert_buyer_eligible(
            buyer_id=buyer_id,
            order_total_centavos=order.total.centavos,
        )

        product.reserve_stock(quantity)
        await self._products.save(product)

        initial_event = OrderEvent(
            id=uuid7(),
            order_id=order.id,
            from_status=None,
            to_status=OrderStatus.AWAITING_VENDOR,
            actor_id=buyer_id,
            reason="COD order placed",
            created_at=now,
        )
        order.events.append(initial_event)
        await self._orders.save(order)
        await self._orders.append_event(initial_event)

        await self._events.publish(
            DomainEvent(
                event_type="order.placed",
                aggregate_id=order.id,
                payload={
                    "order_code": order.order_code,
                    "vendor_id": str(order.vendor_id),
                    "buyer_id": str(order.buyer_id),
                    "total_centavos": order.total.centavos,
                },
            )
        )
        if self._vendor_alerts is not None:
            await self._vendor_alerts.send_new_order_alert(
                vendor_owner_id=vendor.owner_user_id,
                order_id=order.id,
            )
        return order

    async def vendor_transition(
        self,
        *,
        owner_user_id: UUID,
        order_id: UUID,
        target_status: OrderStatus,
        reason: str = "",
    ) -> Order:
        vendor = await self._vendors.get_by_owner(owner_user_id)
        if vendor is None:
            raise ForbiddenError("No vendor profile for this user")
        order = await self._require_order(order_id)
        if order.vendor_id != vendor.id:
            raise ForbiddenError("Order does not belong to this vendor")
        if target_status not in {
            OrderStatus.ACCEPTED,
            OrderStatus.PREPARING,
            OrderStatus.READY,
            OrderStatus.CANCELLED,
        }:
            raise ValidationError("Unsupported vendor transition")

        event = order.transition(
            target_status,
            actor_id=owner_user_id,
            now=self._clock.now(),
            reason=reason,
        )
        await self._orders.save(order)
        await self._orders.append_event(event)
        if target_status == OrderStatus.CANCELLED:
            await self._restore_product_stock(order)
        await self._events.publish(
            DomainEvent(
                event_type=f"order.{target_status.value}",
                aggregate_id=order.id,
                payload={"order_id": str(order.id), "vendor_id": str(vendor.id)},
            )
        )
        if target_status == OrderStatus.READY and self._ready_dispatcher is not None:
            await self._ready_dispatcher.dispatch_ready_order(order.id)
            refreshed = await self._orders.get_by_id(order.id)
            if refreshed is not None:
                return refreshed
        return order

    async def report_vendor_delay(
        self,
        *,
        owner_user_id: UUID,
        order_id: UUID,
        delay_minutes: int,
        reason: str,
    ) -> tuple[Order, bool]:
        """FR-VEN-04: vendor reports prep delay and re-evaluates delivery promise."""
        if delay_minutes <= 0:
            raise ValidationError("Delay minutes must be greater than zero")
        cleaned_reason = reason.strip()
        if not cleaned_reason:
            raise ValidationError("A reason is required when reporting a preparation delay")
        vendor = await self._vendors.get_by_owner(owner_user_id)
        if vendor is None:
            raise ForbiddenError("No vendor profile for this user")
        order = await self._require_order(order_id)
        if order.vendor_id != vendor.id:
            raise ForbiddenError("Order does not belong to this vendor")
        if order.status not in {OrderStatus.ACCEPTED, OrderStatus.PREPARING}:
            raise ValidationError("Delays can only be reported while accepted or preparing")

        now = self._clock.now()
        order.vendor_delay_minutes = delay_minutes
        order.vendor_delay_reason = cleaned_reason
        late_risk = (now + timedelta(minutes=delay_minutes + 30)) > order.window.end
        event = OrderEvent(
            id=uuid7(),
            order_id=order.id,
            from_status=order.status,
            to_status=order.status,
            actor_id=owner_user_id,
            reason=f"Vendor reported {delay_minutes}m delay: {cleaned_reason}",
            created_at=now,
        )
        order.events.append(event)
        await self._orders.save(order)
        await self._orders.append_event(event)
        await self._events.publish(
            DomainEvent(
                event_type="order.vendor_delayed",
                aggregate_id=order.id,
                payload={
                    "order_id": str(order.id),
                    "vendor_id": str(vendor.id),
                    "buyer_id": str(order.buyer_id),
                    "delay_minutes": delay_minutes,
                    "reason": cleaned_reason,
                    "late_risk": late_risk,
                },
            )
        )
        if self._vendor_alerts is not None:
            await self._vendor_alerts.send_delay_alert(
                buyer_id=order.buyer_id,
                order_id=order.id,
                order_code=order.order_code,
                delay_minutes=delay_minutes,
                reason=cleaned_reason,
                late_risk=late_risk,
            )
        return order, late_risk

    async def rider_pickup(self, *, rider_user_id: UUID, order_id: UUID) -> Order:
        rider, order = await self._require_assigned_rider_and_order(rider_user_id, order_id)
        if (
            order.payer_mode == PayerMode.BUYER_PREPAY
            and self._prepay_lookup is not None
            and not await self._prepay_lookup.has_collected_cash(order.id)
        ):
            raise ConflictError(
                "Collect pre-pay COD cash from the buyer before picking up from the vendor"
            )
        event = order.transition(
            OrderStatus.PICKED_UP,
            actor_id=rider.user_id,
            now=self._clock.now(),
            reason="Picked up from vendor",
        )
        await self._orders.save(order)
        await self._orders.append_event(event)
        await self._events.publish(
            DomainEvent(
                event_type="order.picked_up",
                aggregate_id=order.id,
                payload={"rider_id": str(rider.id)},
            )
        )
        return order

    async def rider_deliver(
        self,
        *,
        rider_user_id: UUID,
        order_id: UUID,
        photo_url: str,
        recipient_code: str | None = None,
    ) -> tuple[Order, DeliveryProof]:
        rider, order = await self._require_assigned_rider_and_order(rider_user_id, order_id)
        now = self._clock.now()
        proof = order.build_delivery_proof(
            rider_id=rider.id,
            photo_url=photo_url,
            recipient_code=recipient_code,
            now=now,
        )
        event = order.transition(
            OrderStatus.DELIVERED,
            actor_id=rider.user_id,
            now=now,
            reason="Delivered with proof",
        )
        await self._proofs.save(proof)
        await self._orders.save(order)
        await self._orders.append_event(event)
        if (
            order.payer_mode == PayerMode.BUYER_PREPAY
            and self._prepay_lookup is not None
            and await self._prepay_lookup.has_collected_cash(order.id)
        ):
            cash_ev = order.transition(
                OrderStatus.CASH_COLLECTED,
                actor_id=rider.user_id,
                now=now,
                reason="Pre-paid COD order delivered",
            )
            await self._orders.save(order)
            await self._orders.append_event(cash_ev)
        assignment = await self._assignments.get_active_for_order(order.id)
        if assignment is not None:
            assignment.complete(now)
            await self._assignments.save(assignment)
        await self._events.publish(
            DomainEvent(
                event_type="order.delivered",
                aggregate_id=order.id,
                payload={
                    "rider_id": str(rider.id),
                    "buyer_id": str(order.buyer_id),
                    "late": now > order.window.end,
                },
            )
        )
        return order, proof

    async def rider_report_delivery_issue(
        self,
        *,
        rider_user_id: UUID,
        order_id: UUID,
        outcome: str,
        reason: str,
        contact_attempts: int = 1,
        waited_minutes: int = 5,
        return_to_vendor: bool = False,
        no_cash_available: bool = False,
    ) -> tuple[Order, bool]:
        """FR-DEL-03 / FR-PAY-03: record door refusal or failed delivery + COD strike."""
        if outcome not in {OrderStatus.REFUSED_AT_DOOR.value, OrderStatus.FAILED_DELIVERY.value}:
            raise ValidationError("Unsupported delivery issue outcome")
        cleaned_reason = reason.strip()
        if not cleaned_reason:
            raise ValidationError("A reason is required when reporting a delivery issue")

        rider, order = await self._require_assigned_rider_and_order(rider_user_id, order_id)
        now = self._clock.now()
        target = OrderStatus(outcome)
        details = (
            f"{cleaned_reason} "
            f"(attempts={max(0, contact_attempts)}, waited={max(0, waited_minutes)}m"
            f"{', return_to_vendor' if return_to_vendor else ''}"
            f"{', no_cash_available' if no_cash_available else ''})"
        )
        event = order.transition(target, actor_id=rider.user_id, now=now, reason=details)
        await self._orders.save(order)
        await self._orders.append_event(event)

        assignment = await self._assignments.get_active_for_order(order.id)
        if assignment is not None:
            assignment.complete(now)
            await self._assignments.save(assignment)

        counts_as_strike = (
            target == OrderStatus.REFUSED_AT_DOOR or no_cash_available
        )
        if counts_as_strike and self._strike_recorder is not None:
            await self._strike_recorder.record_buyer_strike(
                buyer_id=order.buyer_id,
                order_id=order.id,
                reason=details[:250],
            )

        await self._events.publish(
            DomainEvent(
                event_type=f"order.{target.value}",
                aggregate_id=order.id,
                payload={
                    "rider_id": str(rider.id),
                    "buyer_id": str(order.buyer_id),
                    "counts_as_strike": counts_as_strike,
                    "return_to_vendor": return_to_vendor,
                },
            )
        )
        return order, counts_as_strike

    async def cancel_order(
        self,
        *,
        actor_id: UUID,
        order_id: UUID,
        reason: str,
    ) -> Order:
        order = await self._require_order(order_id)
        if order.buyer_id != actor_id:
            raise ForbiddenError("Only the buyer can cancel this order here")
        event, strike = order.cancel(actor_id=actor_id, now=self._clock.now(), reason=reason)
        await self._orders.save(order)
        await self._orders.append_event(event)
        await self._restore_product_stock(order)
        await self._events.publish(
            DomainEvent(
                event_type="order.cancelled",
                aggregate_id=order.id,
                payload={"buyer_id": str(order.buyer_id), "counts_as_strike": strike},
            )
        )
        return order

    async def _restore_product_stock(self, order: Order) -> None:
        product = await self._products.get_by_id(order.product_id)
        if product is not None:
            product.stock_qty += order.quantity
            await self._products.save(product)

    async def get_order_for_buyer(self, *, buyer_id: UUID, order_id: UUID) -> Order:
        order = await self._require_order(order_id)
        if order.buyer_id != buyer_id:
            raise ForbiddenError("Order does not belong to this buyer")
        return order

    async def _require_order(self, order_id: UUID) -> Order:
        order = await self._orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Order not found")
        return order

    async def _require_assigned_rider_and_order(
        self, rider_user_id: UUID, order_id: UUID
    ) -> tuple[object, Order]:
        rider = await self._riders.get_by_user(rider_user_id)
        if rider is None:
            raise ForbiddenError("No rider profile registered")
        order = await self._require_order(order_id)
        assignment = await self._assignments.get_active_for_order(order.id)
        if assignment is None or assignment.rider_id != rider.id:
            raise ForbiddenError("Order is not actively assigned to this rider")
        return rider, order

"""Cash & Settlement use cases: COD collection, SLA fee waiver, remittances, payouts (PRD 7.5)."""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID

from core_api.modules.cash.domain.models import (
    BalancedTransactionBuilder,
    BuyerCodStrike,
    CashRemittance,
    CodCollection,
    RiderCashBalance,
    VendorPayout,
    assert_buyer_cod_limit,
)
from core_api.modules.cash.domain.ports import (
    BuyerStrikeRepository,
    CashRemittanceRepository,
    CodCollectionRepository,
    LedgerRepository,
    RiderCashBalanceRepository,
    VendorPayoutRepository,
)
from typing import Protocol

from core_api.modules.orders.domain.models import OrderEvent, PayerMode
from core_api.modules.orders.domain.ports import OrderRepository
from core_api.modules.orders.domain.state_machine import OrderStatus
from zippo_shared.domain.contracts import DeliveryAssignmentDTO, RiderSummaryDTO


class RiderRepository(Protocol):
    async def get_by_id(self, rider_id: UUID) -> RiderSummaryDTO | None: ...

    async def get_by_user(self, user_id: UUID) -> RiderSummaryDTO | None: ...


class DeliveryAssignmentRepository(Protocol):
    async def get_active_for_order(self, order_id: UUID) -> DeliveryAssignmentDTO | None: ...

    async def save(self, assignment: DeliveryAssignmentDTO) -> None: ...
from zippo_shared.application.events import DomainEvent
from zippo_shared.application.ports import Clock, EventPublisher, IdGenerator
from zippo_shared.domain.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from zippo_shared.domain.value_objects import Money, uuid7


class CashService:
    """Orchestrates COD collection, double-entry ledger postings, remittances, and payouts."""

    def __init__(
        self,
        *,
        orders: OrderRepository,
        riders: RiderRepository,
        assignments: DeliveryAssignmentRepository,
        ledger: LedgerRepository,
        balances: RiderCashBalanceRepository,
        collections: CodCollectionRepository,
        remittances: CashRemittanceRepository,
        payouts: VendorPayoutRepository,
        strikes: BuyerStrikeRepository,
        clock: Clock,
        ids: IdGenerator,
        events: EventPublisher,
        rider_carry_cap_centavos: int = 500_000,
        new_buyer_cod_cap_centavos: int = 150_000,
        cod_strike_block_after: int = 3,
        commission_bps: int = 1200,
        late_waiver_grace_minutes: int = 15,
    ) -> None:
        self._orders = orders
        self._riders = riders
        self._assignments = assignments
        self._ledger = ledger
        self._balances = balances
        self._collections = collections
        self._remittances = remittances
        self._payouts = payouts
        self._strikes = strikes
        self._clock = clock
        self._ids = ids
        self._events = events
        self._carry_cap = rider_carry_cap_centavos
        self._base_cod_cap = Money(centavos=new_buyer_cod_cap_centavos)
        self._cod_strike_block_after = max(1, cod_strike_block_after)
        self._commission_bps = commission_bps
        self._late_grace_minutes = late_waiver_grace_minutes

    async def assert_buyer_eligible(self, *, buyer_id: UUID, order_total_centavos: int) -> None:
        """CodRiskChecker port implementation enforcing COD strike caps (FR-PAY-05)."""
        strike_count = await self._strikes.count_by_buyer(buyer_id)
        assert_buyer_cod_limit(
            base_cap=self._base_cod_cap,
            strike_count=strike_count,
            order_total=Money(centavos=order_total_centavos),
            block_after_strikes=self._cod_strike_block_after,
        )

    async def record_cod_collection(
        self,
        *,
        rider_user_id: UUID,
        order_id: UUID,
    ) -> tuple[CodCollection, RiderCashBalance]:
        """Idempotently record cash collected at the door and post double-entry ledger lines."""
        rider = await self._riders.get_by_user(rider_user_id)
        if rider is None:
            raise ForbiddenError("No rider profile for user")
        existing = await self._collections.get_by_order(order_id)
        if existing is not None:
            bal = await self._balances.get_or_create(
                rider.id, carry_cap_centavos=self._carry_cap
            )
            return existing, bal

        order = await self._orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Order not found")
        is_prepay_stop = (
            order.payer_mode == PayerMode.BUYER_PREPAY
            and order.status == OrderStatus.RIDER_ASSIGNED
        )
        if order.status != OrderStatus.DELIVERED and not is_prepay_stop:
            raise ConflictError("Order must be delivered before collecting COD cash")

        now = self._clock.now()
        # FR-PAY-03: If promised window is missed beyond threshold, waive delivery fee
        fee_waived = (
            not is_prepay_stop
            and now > (order.window.end + timedelta(minutes=self._late_grace_minutes))
        )
        collect_amount = (
            order.total - order.delivery_fee if fee_waived else order.total
        )
        if collect_amount.centavos < 0:
            collect_amount = Money.zero()

        commission = order.subtotal.percentage_bps(self._commission_bps)
        vendor_share = order.subtotal - commission
        rider_share = (
            Money.zero() if fee_waived else (order.delivery_fee + order.prepay_fee)
        )
        zippo_share = collect_amount - vendor_share - rider_share

        postings = [
            ("rider_cash", collect_amount, Money.zero(), f"COD collected for {order.order_code}"),
            ("vendor_payable", Money.zero(), vendor_share, f"Vendor share {order.order_code}"),
            ("rider_payable", Money.zero(), rider_share, f"Rider earnings {order.order_code}"),
            ("zippo_revenue", Money.zero(), zippo_share, f"Commission & fees {order.order_code}"),
        ]
        entries = BalancedTransactionBuilder.build_group(
            postings=[p for p in postings if p[1].centavos > 0 or p[2].centavos > 0],
            order_id=order.id,
            now=now,
        )
        await self._ledger.append_group(entries)

        collection = CodCollection(
            id=self._ids.next_id(),
            order_id=order.id,
            rider_id=rider.id,
            amount=collect_amount,
            fee_waived=fee_waived,
            collected_at=now,
        )
        await self._collections.save(collection)

        bal = await self._balances.get_or_create(rider.id, carry_cap_centavos=self._carry_cap)
        bal.record_collection(collect_amount, now)
        await self._balances.save(bal)

        if is_prepay_stop:
            ev = OrderEvent(
                id=uuid7(),
                order_id=order.id,
                from_status=order.status,
                to_status=order.status,
                actor_id=rider_user_id,
                reason="Pre-pickup COD cash collected from buyer",
                created_at=now,
            )
            await self._orders.append_event(ev)
        else:
            ev = order.transition(
                OrderStatus.CASH_COLLECTED,
                actor_id=rider_user_id,
                now=now,
                reason="COD cash collected",
            )
            await self._orders.save(order)
            await self._orders.append_event(ev)

        if bal.exceeds_carry_cap:
            await self._events.publish(
                DomainEvent(
                    event_type="cash.carry_cap_reached",
                    aggregate_id=rider.id,
                    payload={"balance_centavos": bal.balance.centavos},
                )
            )
        await self._events.publish(
            DomainEvent(
                event_type="cash.collected",
                aggregate_id=order.id,
                payload={"amount_centavos": collect_amount.centavos, "fee_waived": fee_waived},
            )
        )
        return collection, bal

    async def submit_remittance(
        self,
        *,
        rider_user_id: UUID,
        remitted_centavos: int,
    ) -> CashRemittance:
        rider = await self._riders.get_by_user(rider_user_id)
        if rider is None:
            raise ForbiddenError("No rider profile for user")
        bal = await self._balances.get_or_create(rider.id, carry_cap_centavos=self._carry_cap)
        now = self._clock.now()
        remitted = Money(centavos=remitted_centavos)
        variance = bal.balance - remitted

        remittance = CashRemittance(
            id=self._ids.next_id(),
            rider_id=rider.id,
            expected=bal.balance,
            remitted=remitted,
            variance=variance,
            status="balanced" if variance.centavos == 0 else "variance_pending",
            reconciled_by=None,
            created_at=now,
        )
        await self._remittances.save(remittance)

        cleared = remitted if remitted <= bal.balance else bal.balance
        if cleared.centavos > 0:
            entries = BalancedTransactionBuilder.build_group(
                postings=[
                    ("zippo_cash_bank", cleared, Money.zero(), "Rider cash remittance"),
                    ("rider_cash", Money.zero(), cleared, "Clear rider cash balance"),
                ],
                order_id=None,
                now=now,
            )
            await self._ledger.append_group(entries)
            bal.clear_remittance(cleared, now)
            await self._balances.save(bal)

            remaining_to_settle = cleared.centavos
            collected_orders = [
                o for o in await self._orders.list_all() if o.status == OrderStatus.CASH_COLLECTED
            ]
            collected_orders.sort(key=lambda o: o.created_at or now)
            for order in collected_orders:
                col = await self._collections.get_by_order(order.id)
                if col is None or col.rider_id != rider.id:
                    continue
                if bal.balance.centavos == 0 or remaining_to_settle >= col.amount.centavos:
                    ev = order.transition(
                        OrderStatus.CASH_REMITTED,
                        actor_id=rider_user_id,
                        now=now,
                        reason="COD cash remitted to ZIPPO",
                    )
                    await self._orders.save(order)
                    await self._orders.append_event(ev)
                    remaining_to_settle -= col.amount.centavos

        await self._events.publish(
            DomainEvent(
                event_type="cash.remittance_submitted",
                aggregate_id=remittance.id,
                payload={
                    "rider_id": str(rider.id),
                    "variance_centavos": variance.centavos,
                    "status": remittance.status,
                },
            )
        )
        return remittance

    async def generate_vendor_payout(
        self,
        *,
        vendor_id: UUID,
        period_label: str,
    ) -> VendorPayout:
        """Compute payout statement from remitted COD vendor orders (FR-VEN-05)."""
        vendor_orders = await self._orders.list_by_vendor(vendor_id)
        eligible = [
            o
            for o in vendor_orders
            if o.status == OrderStatus.CASH_REMITTED and o.payout_id is None
        ]
        if not eligible:
            raise ConflictError("No remitted COD orders ready for vendor payout")
        gross_c = sum(o.subtotal.centavos for o in eligible)
        gross = Money(centavos=gross_c)
        commission = gross.percentage_bps(self._commission_bps)
        net = gross - commission
        payout = VendorPayout(
            id=self._ids.next_id(),
            vendor_id=vendor_id,
            period_label=period_label,
            gross=gross,
            commission=commission,
            net=net,
            status="scheduled",
            created_at=self._clock.now(),
        )
        await self._payouts.save(payout)
        for o in eligible:
            o.payout_id = payout.id
            await self._orders.save(o)
        return payout

    async def mark_vendor_payout_paid(
        self,
        *,
        payout_id: UUID,
        actor_id: UUID,
        transfer_reference: str,
    ) -> VendorPayout:
        """Record manual outbound bank/e-wallet COD payout transfer (no gateway required)."""
        cleaned_ref = transfer_reference.strip()
        if not cleaned_ref:
            raise ValidationError("Transfer reference is required")
        payout = await self._payouts.get_by_id(payout_id)
        if payout is None:
            raise NotFoundError("Vendor payout statement not found")
        if payout.status == "paid":
            raise ConflictError("Vendor payout has already been marked as paid")

        now = self._clock.now()
        if payout.net.centavos > 0:
            entries = BalancedTransactionBuilder.build_group(
                postings=[
                    (
                        "vendor_payable",
                        payout.net,
                        Money.zero(),
                        f"Vendor payout {payout.period_label} ({cleaned_ref})",
                    ),
                    (
                        "zippo_cash_bank",
                        Money.zero(),
                        payout.net,
                        f"Outbound transfer {cleaned_ref}",
                    ),
                ],
                order_id=None,
                now=now,
            )
            await self._ledger.append_group(entries)

        payout.status = "paid"
        payout.paid_at = now
        payout.transfer_reference = cleaned_ref
        payout.paid_by = actor_id
        await self._payouts.save(payout)
        await self._events.publish(
            DomainEvent(
                event_type="cash.vendor_payout_paid",
                aggregate_id=payout.id,
                payload={
                    "vendor_id": str(payout.vendor_id),
                    "net_centavos": payout.net.centavos,
                    "transfer_reference": cleaned_ref,
                },
            )
        )
        return payout

    async def record_buyer_strike(
        self,
        *,
        buyer_id: UUID,
        order_id: UUID,
        reason: str,
    ) -> BuyerCodStrike:
        strike = BuyerCodStrike(
            id=self._ids.next_id(),
            buyer_id=buyer_id,
            order_id=order_id,
            reason=reason,
            created_at=self._clock.now(),
        )
        await self._strikes.add(strike)
        return strike

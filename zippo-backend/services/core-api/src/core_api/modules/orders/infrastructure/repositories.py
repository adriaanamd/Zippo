"""SQLAlchemy repository adapters for orders and delivery proofs."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core_api.modules.orders.domain.models import DeliveryProof, Order, OrderEvent, PayerMode
from core_api.modules.orders.domain.state_machine import OrderStatus
from core_api.modules.orders.infrastructure.models import DeliveryProofORM, OrderEventORM, OrderORM
from zippo_shared.domain.value_objects import GeoPoint, Money, TimeWindow


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


class SqlAlchemyOrderRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, order_id: UUID) -> Order | None:
        row = await self._session.get(OrderORM, order_id)
        return self._to_domain(row) if row else None

    async def get_by_idempotency_key(self, key: str) -> Order | None:
        stmt = select(OrderORM).where(OrderORM.idempotency_key == key)
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return self._to_domain(row) if row else None

    async def list_by_buyer(self, buyer_id: UUID) -> list[Order]:
        stmt = (
            select(OrderORM)
            .where(OrderORM.buyer_id == buyer_id)
            .order_by(OrderORM.created_at.desc())
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def list_by_vendor(self, vendor_id: UUID) -> list[Order]:
        stmt = (
            select(OrderORM)
            .where(OrderORM.vendor_id == vendor_id)
            .order_by(OrderORM.created_at.desc())
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def list_all(self) -> list[Order]:
        stmt = select(OrderORM).order_by(OrderORM.created_at.desc())
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def save(self, order: Order) -> None:
        row = await self._session.get(OrderORM, order.id)
        if row is None:
            self._session.add(
                OrderORM(
                    id=order.id,
                    order_code=order.order_code,
                    idempotency_key=order.idempotency_key,
                    buyer_id=order.buyer_id,
                    vendor_id=order.vendor_id,
                    product_id=order.product_id,
                    gift_request_id=order.gift_request_id,
                    quantity=order.quantity,
                    unit_price_centavos=order.unit_price.centavos,
                    budget_max_centavos=order.budget_max.centavos if order.budget_max else None,
                    subtotal_centavos=order.subtotal.centavos,
                    delivery_fee_centavos=order.delivery_fee.centavos,
                    service_fee_centavos=order.service_fee.centavos,
                    prepay_fee_centavos=order.prepay_fee.centavos,
                    discount_centavos=order.discount.centavos,
                    total_centavos=order.total.centavos,
                    payer_mode=order.payer_mode.value,
                    status=order.status.value,
                    window_start=order.window.start,
                    window_end=order.window.end,
                    recipient_name=order.recipient_name,
                    recipient_address=order.recipient_address,
                    recipient_lat=order.recipient_point.lat,
                    recipient_lng=order.recipient_point.lng,
                    prepay_address=order.prepay_address,
                    prepay_lat=order.prepay_point.lat if order.prepay_point else None,
                    prepay_lng=order.prepay_point.lng if order.prepay_point else None,
                    delivery_notes=order.delivery_notes,
                    is_surprise=order.is_surprise,
                    hide_sender_name=order.hide_sender_name,
                    gift_message=order.gift_message,
                    expected_recipient_code=order.expected_recipient_code,
                    vendor_accept_deadline=order.vendor_accept_deadline,
                    vendor_delay_minutes=order.vendor_delay_minutes,
                    vendor_delay_reason=order.vendor_delay_reason,
                    payout_id=order.payout_id,
                    created_at=order.created_at or datetime.now(UTC),
                )
            )
        else:
            row.status = order.status.value
            row.vendor_accept_deadline = order.vendor_accept_deadline
            row.vendor_delay_minutes = order.vendor_delay_minutes
            row.vendor_delay_reason = order.vendor_delay_reason
            row.payout_id = order.payout_id
        await self._session.flush()

    async def append_event(self, event: OrderEvent) -> None:
        self._session.add(
            OrderEventORM(
                id=event.id,
                order_id=event.order_id,
                from_status=event.from_status.value if event.from_status else None,
                to_status=event.to_status.value,
                actor_id=event.actor_id,
                reason=event.reason,
                created_at=event.created_at,
            )
        )
        await self._session.flush()

    @staticmethod
    def _to_domain(row: OrderORM) -> Order:
        return Order(
            id=row.id,
            order_code=row.order_code,
            idempotency_key=row.idempotency_key,
            buyer_id=row.buyer_id,
            vendor_id=row.vendor_id,
            product_id=row.product_id,
            quantity=row.quantity,
            unit_price=Money(centavos=row.unit_price_centavos),
            delivery_fee=Money(centavos=row.delivery_fee_centavos),
            service_fee=Money(centavos=row.service_fee_centavos),
            prepay_fee=Money(centavos=row.prepay_fee_centavos),
            discount=Money(centavos=row.discount_centavos),
            payer_mode=PayerMode(row.payer_mode),
            window=TimeWindow(start=_utc(row.window_start), end=_utc(row.window_end)),
            recipient_name=row.recipient_name,
            recipient_address=row.recipient_address,
            recipient_point=GeoPoint(lat=row.recipient_lat, lng=row.recipient_lng),
            prepay_address=row.prepay_address,
            prepay_point=(
                GeoPoint(lat=row.prepay_lat, lng=row.prepay_lng)
                if row.prepay_lat is not None and row.prepay_lng is not None
                else None
            ),
            delivery_notes=row.delivery_notes,
            is_surprise=row.is_surprise,
            hide_sender_name=row.hide_sender_name,
            gift_message=row.gift_message,
            expected_recipient_code=row.expected_recipient_code,
            budget_max=Money(centavos=row.budget_max_centavos) if row.budget_max_centavos else None,
            status=OrderStatus(row.status),
            events=[
                OrderEvent(
                    id=e.id,
                    order_id=e.order_id,
                    from_status=OrderStatus(e.from_status) if e.from_status else None,
                    to_status=OrderStatus(e.to_status),
                    actor_id=e.actor_id,
                    reason=e.reason,
                    created_at=_utc(e.created_at),
                )
                for e in row.events
            ],
            created_at=_utc(row.created_at),
            vendor_accept_deadline=(
                _utc(row.vendor_accept_deadline) if row.vendor_accept_deadline else None
            ),
            vendor_delay_minutes=row.vendor_delay_minutes,
            vendor_delay_reason=row.vendor_delay_reason,
            payout_id=row.payout_id,
            gift_request_id=row.gift_request_id,
        )


class SqlAlchemyDeliveryProofRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_order(self, order_id: UUID) -> DeliveryProof | None:
        stmt = select(DeliveryProofORM).where(DeliveryProofORM.order_id == order_id)
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None
        return DeliveryProof(
            id=row.id,
            order_id=row.order_id,
            rider_id=row.rider_id,
            photo_url=row.photo_url,
            recipient_code=row.recipient_code,
            delivered_at=_utc(row.delivered_at),
        )

    async def save(self, proof: DeliveryProof) -> None:
        self._session.add(
            DeliveryProofORM(
                id=proof.id,
                order_id=proof.order_id,
                rider_id=proof.rider_id,
                photo_url=proof.photo_url,
                recipient_code=proof.recipient_code,
                delivered_at=proof.delivered_at,
            )
        )
        await self._session.flush()

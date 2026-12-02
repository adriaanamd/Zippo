"""SQLAlchemy ORM models for orders, immutable order events, and delivery proofs."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from zippo.modules.intelligence.infrastructure.repositories import GiftRequestORM  # noqa: F401
from zippo.shared.infrastructure.database import Base


class OrderORM(Base):
    __tablename__ = "orders"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    order_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    buyer_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    vendor_id: Mapped[UUID] = mapped_column(ForeignKey("vendors.id"), nullable=False, index=True)
    product_id: Mapped[UUID] = mapped_column(ForeignKey("products.id"), nullable=False)
    gift_request_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("gift_requests.id"), nullable=True, index=True
    )
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    unit_price_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    budget_max_centavos: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    subtotal_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    delivery_fee_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    service_fee_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    prepay_fee_centavos: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    discount_centavos: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    total_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    payer_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    window_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recipient_name: Mapped[str] = mapped_column(String(255), nullable=False)
    recipient_address: Mapped[str] = mapped_column(Text, nullable=False)
    recipient_lat: Mapped[float] = mapped_column(Float, nullable=False)
    recipient_lng: Mapped[float] = mapped_column(Float, nullable=False)
    prepay_address: Mapped[str] = mapped_column(Text, default="", nullable=False)
    prepay_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    prepay_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    delivery_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_surprise: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hide_sender_name: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    gift_message: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    expected_recipient_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    vendor_accept_deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    vendor_delay_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    vendor_delay_reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    payout_id: Mapped[UUID | None] = mapped_column(ForeignKey("payouts.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    events: Mapped[list[OrderEventORM]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="OrderEventORM.created_at",
    )


class OrderEventORM(Base):
    __tablename__ = "order_events"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    order: Mapped[OrderORM] = relationship(back_populates="events")


class DeliveryProofORM(Base):
    __tablename__ = "delivery_proofs"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    rider_id: Mapped[UUID] = mapped_column(ForeignKey("riders.id"), nullable=False)
    photo_url: Mapped[str] = mapped_column(String(512), nullable=False)
    recipient_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    delivered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

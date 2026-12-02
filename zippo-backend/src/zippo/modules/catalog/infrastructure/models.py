"""SQLAlchemy ORM models for vendors, vendor hours/documents, and products."""

from __future__ import annotations

from datetime import datetime, time
from uuid import UUID

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
    Time,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from zippo.shared.infrastructure.database import Base


class VendorORM(Base):
    __tablename__ = "vendors"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    owner_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id"), unique=True, nullable=False
    )
    shop_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    logo_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    area: Mapped[str] = mapped_column(String(128), nullable=False)
    address_line: Mapped[str] = mapped_column(String(255), nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    hourly_capacity: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    is_local: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_open: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    approval_status: Mapped[str] = mapped_column(
        String(32), default="pending_review", nullable=False
    )
    reliability_score: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    payout_method: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    payout_account_name: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    payout_account_number: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    payout_cadence: Mapped[str] = mapped_column(String(32), default="weekly", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    hours: Mapped[list[VendorHoursORM]] = relationship(
        back_populates="vendor",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class VendorMemberORM(Base):
    __tablename__ = "vendor_members"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    vendor_id: Mapped[UUID] = mapped_column(
        ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False)


class VendorHoursORM(Base):
    __tablename__ = "vendor_hours"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    vendor_id: Mapped[UUID] = mapped_column(
        ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False
    )
    weekday: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    open_time: Mapped[time] = mapped_column(Time, nullable=False)
    close_time: Mapped[time] = mapped_column(Time, nullable=False)
    is_closed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    vendor: Mapped[VendorORM] = relationship(back_populates="hours")


class VendorDocumentORM(Base):
    __tablename__ = "vendor_documents"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    vendor_id: Mapped[UUID] = mapped_column(
        ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False
    )
    doc_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_url: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending_review", nullable=False)
    reviewed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ProductORM(Base):
    __tablename__ = "products"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    vendor_id: Mapped[UUID] = mapped_column(
        ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category_name: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    image_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    price_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    lead_time_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    stock_qty: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    tier: Mapped[str] = mapped_column(String(32), default="standard", nullable=False)
    is_food: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allergen_info: Mapped[str] = mapped_column(Text, default="", nullable=False)
    occasion_tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    recipient_tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    style_tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    impression_count: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

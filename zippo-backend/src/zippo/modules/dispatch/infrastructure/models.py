"""SQLAlchemy ORM models for dispatch (riders, shifts, locations, zones, offers, assignments)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from zippo.shared.infrastructure.database import Base


class ServiceZoneORM(Base):
    __tablename__ = "serviceable_zones"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    base_fee_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    polygon_geojson: Mapped[list[list[float]]] = mapped_column(JSON, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class RiderORM(Base):
    __tablename__ = "riders"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    vehicle_type: Mapped[str] = mapped_column(String(32), default="motorcycle", nullable=False)
    capacity_units: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(32), default="pending_docs", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RiderDocumentORM(Base):
    __tablename__ = "rider_documents"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    rider_id: Mapped[UUID] = mapped_column(
        ForeignKey("riders.id", ondelete="CASCADE"), nullable=False
    )
    doc_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_url: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending_docs", nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RiderShiftORM(Base):
    __tablename__ = "rider_shifts"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    rider_id: Mapped[UUID] = mapped_column(
        ForeignKey("riders.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default="online", nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RiderLocationORM(Base):
    __tablename__ = "rider_locations"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    rider_id: Mapped[UUID] = mapped_column(
        ForeignKey("riders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DispatchOfferORM(Base):
    __tablename__ = "dispatch_offers"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    order_id: Mapped[UUID] = mapped_column(Uuid, nullable=False, index=True)
    rider_id: Mapped[UUID] = mapped_column(
        ForeignKey("riders.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DeliveryAssignmentORM(Base):
    __tablename__ = "delivery_assignments"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    order_id: Mapped[UUID] = mapped_column(Uuid, nullable=False, index=True)
    rider_id: Mapped[UUID] = mapped_column(
        ForeignKey("riders.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

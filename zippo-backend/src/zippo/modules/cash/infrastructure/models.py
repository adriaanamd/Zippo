"""SQLAlchemy ORM models for double-entry ledger, COD collections, remittances, and payouts."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from zippo.shared.infrastructure.database import Base


class LedgerAccountORM(Base):
    __tablename__ = "ledger_accounts"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    account_type: Mapped[str] = mapped_column(String(32), nullable=False)


class LedgerEntryORM(Base):
    __tablename__ = "ledger_entries"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    transaction_group_id: Mapped[UUID] = mapped_column(Uuid, nullable=False, index=True)
    account_id: Mapped[UUID] = mapped_column(ForeignKey("ledger_accounts.id"), nullable=False)
    order_id: Mapped[UUID | None] = mapped_column(ForeignKey("orders.id"), nullable=True)
    debit_centavos: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    credit_centavos: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    memo: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RiderCashBalanceORM(Base):
    __tablename__ = "rider_cash_balances"

    rider_id: Mapped[UUID] = mapped_column(ForeignKey("riders.id"), primary_key=True)
    balance_centavos: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    carry_cap_centavos: Mapped[int] = mapped_column(BigInteger, default=500_000, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class CodCollectionORM(Base):
    __tablename__ = "cod_collections"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    order_id: Mapped[UUID] = mapped_column(ForeignKey("orders.id"), unique=True, nullable=False)
    rider_id: Mapped[UUID] = mapped_column(ForeignKey("riders.id"), nullable=False)
    amount_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    fee_waived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class CashRemittanceORM(Base):
    __tablename__ = "cash_remittances"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    rider_id: Mapped[UUID] = mapped_column(ForeignKey("riders.id"), nullable=False)
    expected_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    remitted_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    variance_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reconciled_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class VendorPayoutORM(Base):
    __tablename__ = "payouts"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    vendor_id: Mapped[UUID] = mapped_column(ForeignKey("vendors.id"), nullable=False)
    period_label: Mapped[str] = mapped_column(String(64), nullable=False)
    gross_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    commission_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    net_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="scheduled", nullable=False)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    transfer_reference: Mapped[str] = mapped_column(String(128), default="", nullable=False)
    paid_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class BuyerCodStrikeORM(Base):
    __tablename__ = "buyer_cod_strikes"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    buyer_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    order_id: Mapped[UUID] = mapped_column(ForeignKey("orders.id"), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

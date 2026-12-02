"""Add vendor availability, payout details, staff membership, and order vendor SLA fields.

Revision ID: 0005_vendor_workflow_fields
Revises: 0004_add_prepay_location
Create Date: 2026-12-02 08:10:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0005_vendor_workflow_fields"
down_revision: str | Sequence[str] | None = "0004_add_prepay_location"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE vendors ADD COLUMN IF NOT EXISTS is_open BOOLEAN NOT NULL DEFAULT TRUE")
    op.execute(
        "ALTER TABLE vendors ADD COLUMN IF NOT EXISTS payout_method TEXT NOT NULL DEFAULT ''"
    )
    op.execute(
        "ALTER TABLE vendors ADD COLUMN IF NOT EXISTS payout_account_name TEXT NOT NULL DEFAULT ''"
    )
    op.execute(
        "ALTER TABLE vendors "
        "ADD COLUMN IF NOT EXISTS payout_account_number TEXT NOT NULL DEFAULT ''"
    )
    op.execute(
        "ALTER TABLE vendors ADD COLUMN IF NOT EXISTS payout_cadence TEXT NOT NULL DEFAULT 'weekly'"
    )
    op.execute("ALTER TABLE payouts ADD COLUMN IF NOT EXISTS paid_at TIMESTAMPTZ")
    op.execute(
        "ALTER TABLE payouts ADD COLUMN IF NOT EXISTS transfer_reference TEXT NOT NULL DEFAULT ''"
    )
    op.execute("ALTER TABLE payouts ADD COLUMN IF NOT EXISTS paid_by UUID REFERENCES users(id)")
    op.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS vendor_accept_deadline TIMESTAMPTZ")
    op.execute(
        "ALTER TABLE orders ADD COLUMN IF NOT EXISTS vendor_delay_minutes INT NOT NULL DEFAULT 0"
    )
    op.execute(
        "ALTER TABLE orders ADD COLUMN IF NOT EXISTS vendor_delay_reason TEXT NOT NULL DEFAULT ''"
    )
    op.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS payout_id UUID REFERENCES payouts(id)")


def downgrade() -> None:
    op.execute("ALTER TABLE orders DROP COLUMN IF EXISTS payout_id")
    op.execute("ALTER TABLE orders DROP COLUMN IF EXISTS vendor_delay_reason")
    op.execute("ALTER TABLE orders DROP COLUMN IF EXISTS vendor_delay_minutes")
    op.execute("ALTER TABLE orders DROP COLUMN IF EXISTS vendor_accept_deadline")
    op.execute("ALTER TABLE payouts DROP COLUMN IF EXISTS paid_by")
    op.execute("ALTER TABLE payouts DROP COLUMN IF EXISTS transfer_reference")
    op.execute("ALTER TABLE payouts DROP COLUMN IF EXISTS paid_at")
    op.execute("ALTER TABLE vendors DROP COLUMN IF EXISTS payout_cadence")
    op.execute("ALTER TABLE vendors DROP COLUMN IF EXISTS payout_account_number")
    op.execute("ALTER TABLE vendors DROP COLUMN IF EXISTS payout_account_name")
    op.execute("ALTER TABLE vendors DROP COLUMN IF EXISTS payout_method")
    op.execute("ALTER TABLE vendors DROP COLUMN IF EXISTS is_open")

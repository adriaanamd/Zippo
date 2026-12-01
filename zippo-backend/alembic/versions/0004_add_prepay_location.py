"""Add orders.prepay_address, prepay_lat, prepay_lng for buyer_prepay cash stops.

Revision ID: 0004_add_prepay_location
Revises: 0003_add_recipient_code
Create Date: 2026-12-01 12:35:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0004_add_prepay_location"
down_revision: str | Sequence[str] | None = "0003_add_recipient_code"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE orders ADD COLUMN IF NOT EXISTS prepay_address TEXT NOT NULL DEFAULT ''"
    )
    op.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS prepay_lat DOUBLE PRECISION")
    op.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS prepay_lng DOUBLE PRECISION")


def downgrade() -> None:
    op.execute("ALTER TABLE orders DROP COLUMN IF EXISTS prepay_lng")
    op.execute("ALTER TABLE orders DROP COLUMN IF EXISTS prepay_lat")
    op.execute("ALTER TABLE orders DROP COLUMN IF EXISTS prepay_address")

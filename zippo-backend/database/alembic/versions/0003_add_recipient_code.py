"""Add orders.expected_recipient_code column for non-surprise POD PIN verification.

Revision ID: 0003_add_recipient_code
Revises: 0002_align_orm_columns
Create Date: 2026-12-01 12:25:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0003_add_recipient_code"
down_revision: str | Sequence[str] | None = "0002_align_orm_columns"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE orders ADD COLUMN IF NOT EXISTS expected_recipient_code VARCHAR(8)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE orders DROP COLUMN IF EXISTS expected_recipient_code")

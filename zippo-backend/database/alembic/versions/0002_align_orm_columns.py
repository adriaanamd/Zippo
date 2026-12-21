"""Align products.image_url and orders.unit_price_centavos with SQLAlchemy ORM models.

Revision ID: 0002_align_orm_columns
Revises: 0001_initial
Create Date: 2026-11-28 14:02:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0002_align_orm_columns"
down_revision: str | Sequence[str] | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE products ADD COLUMN IF NOT EXISTS image_url TEXT")
    op.execute(
        "ALTER TABLE orders ADD COLUMN IF NOT EXISTS unit_price_centavos BIGINT NOT NULL DEFAULT 0"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE orders DROP COLUMN IF EXISTS unit_price_centavos")
    op.execute("ALTER TABLE products DROP COLUMN IF EXISTS image_url")

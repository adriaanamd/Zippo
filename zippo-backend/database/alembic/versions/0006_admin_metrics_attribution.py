"""Link orders to recommendation sessions for admin conversion metrics.

Revision ID: 0006_admin_metrics_attribution
Revises: 0005_vendor_workflow_fields
Create Date: 2026-12-02
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0006_admin_metrics_attribution"
down_revision: str | Sequence[str] | None = "0005_vendor_workflow_fields"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE gift_requests ADD COLUMN IF NOT EXISTS form_started_at TIMESTAMPTZ"
    )
    op.execute(
        "UPDATE gift_requests SET form_started_at = created_at WHERE form_started_at IS NULL"
    )
    op.execute(
        "ALTER TABLE orders ADD COLUMN IF NOT EXISTS gift_request_id UUID "
        "REFERENCES gift_requests(id)"
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_orders_gift_request_id ON orders(gift_request_id)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_orders_gift_request_id")
    op.execute("ALTER TABLE orders DROP COLUMN IF EXISTS gift_request_id")
    op.execute("ALTER TABLE gift_requests DROP COLUMN IF EXISTS form_started_at")

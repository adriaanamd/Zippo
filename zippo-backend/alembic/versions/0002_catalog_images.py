"""Add catalog image references for the expanded staging catalog."""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_catalog_images"
down_revision: str | Sequence[str] | None = "0002_align_orm_columns"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE products ADD COLUMN IF NOT EXISTS image_url TEXT")


def downgrade() -> None:
    op.execute("ALTER TABLE products DROP COLUMN IF EXISTS image_url")

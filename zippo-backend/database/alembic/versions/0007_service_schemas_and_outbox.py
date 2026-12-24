"""Partition PostgreSQL tables into per-service schemas and add worker.outbox_events.

Revision ID: 0007_service_schemas_and_outbox
Revises: 0006_admin_metrics_attribution
Create Date: 2026-12-21
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0007_service_schemas_and_outbox"
down_revision: str | Sequence[str] | None = "0006_admin_metrics_attribution"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SERVICE_TABLE_SCHEMAS: dict[str, tuple[str, ...]] = {
    "core": (
        # identity
        "users",
        "user_roles",
        "sessions",
        "phone_verifications",
        "addresses",
        # catalog
        "vendors",
        "vendor_members",
        "vendor_hours",
        "vendor_documents",
        "categories",
        "products",
        "product_embeddings",
        # orders
        "orders",
        "order_events",
        "delivery_proofs",
        # cash
        "ledger_accounts",
        "ledger_entries",
        "rider_cash_balances",
        "cod_collections",
        "cash_remittances",
        "payouts",
        "buyer_cod_strikes",
        # admin
        "config_versions",
        "feature_flags",
        "audit_log",
    ),
    "mobility": (
        # intelligence
        "gift_requests",
        "recommendation_runs",
        "recommendation_items",
        # dispatch
        "serviceable_zones",
        "riders",
        "rider_documents",
        "rider_shifts",
        "rider_locations",
        "rider_locations_default",
        "dispatch_offers",
        "delivery_assignments",
    ),
    "worker": (
        "jobs",
        "notifications",
        "consents",
    ),
}


def upgrade() -> None:
    bind = op.get_bind()
    is_postgres = bind.dialect.name == "postgresql"

    if is_postgres:
        for schema in SERVICE_TABLE_SCHEMAS:
            op.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")

        # Move existing tables into their owning service schemas; Postgres preserves
        # foreign keys, indexes, triggers, and RLS policies by OID on SET SCHEMA.
        for schema, tables in SERVICE_TABLE_SCHEMAS.items():
            for table in tables:
                op.execute(
                    f"""
                    DO $$
                    BEGIN
                        IF EXISTS (
                            SELECT 1 FROM information_schema.tables
                            WHERE table_schema = 'public' AND table_name = '{table}'
                        ) THEN
                            EXECUTE 'ALTER TABLE public.{table} SET SCHEMA {schema}';
                        END IF;
                    END $$;
                    """
                )

        op.execute(
            """
            CREATE TABLE IF NOT EXISTS worker.outbox_events (
                id UUID PRIMARY KEY,
                event_type VARCHAR(128) NOT NULL,
                aggregate_id UUID,
                source_service VARCHAR(64) NOT NULL DEFAULT 'zippo-api',
                payload JSONB NOT NULL DEFAULT '{}'::jsonb,
                status VARCHAR(32) NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0,
                available_at TIMESTAMPTZ NOT NULL,
                published_at TIMESTAMPTZ,
                last_error TEXT,
                created_at TIMESTAMPTZ NOT NULL
            )
            """
        )
        op.execute(
            """
            CREATE INDEX IF NOT EXISTS ix_outbox_events_pending_due
            ON worker.outbox_events (status, available_at, created_at)
            WHERE status = 'pending'
            """
        )
        op.execute(
            """
            CREATE INDEX IF NOT EXISTS ix_outbox_events_event_type
            ON worker.outbox_events (event_type)
            """
        )
    else:
        op.create_table(
            "outbox_events",
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column("event_type", sa.String(128), nullable=False, index=True),
            sa.Column("aggregate_id", sa.Uuid(), nullable=True, index=True),
            sa.Column("source_service", sa.String(64), nullable=False, server_default="zippo-api"),
            sa.Column("payload", sa.JSON(), nullable=False),
            sa.Column(
                "status",
                sa.String(32),
                nullable=False,
                server_default="pending",
                index=True,
            ),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_error", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    is_postgres = bind.dialect.name == "postgresql"

    if is_postgres:
        op.execute("DROP TABLE IF EXISTS worker.outbox_events")
        for schema, tables in SERVICE_TABLE_SCHEMAS.items():
            for table in reversed(tables):
                op.execute(
                    f"""
                    DO $$
                    BEGIN
                        IF EXISTS (
                            SELECT 1 FROM information_schema.tables
                            WHERE table_schema = '{schema}' AND table_name = '{table}'
                        ) THEN
                            EXECUTE 'ALTER TABLE {schema}.{table} SET SCHEMA public';
                        END IF;
                    END $$;
                    """
                )
        for schema in ("worker", "mobility", "core"):
            op.execute(f"DROP SCHEMA IF EXISTS {schema}")
    else:
        op.drop_table("outbox_events")

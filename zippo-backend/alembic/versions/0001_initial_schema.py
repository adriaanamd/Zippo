"""Initial PostgreSQL schema with PostGIS, pgvector, RLS, and ledger invariants.

Revision ID: 0001_initial
Revises:
Create Date: 2026-11-28 00:00:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0001_initial"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Extensions per PRD 9.3 (PostgreSQL only); postgis & vector enabled when installed
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_available_extensions WHERE name = 'postgis') THEN
                CREATE EXTENSION IF NOT EXISTS postgis;
            END IF;
            IF EXISTS (SELECT 1 FROM pg_available_extensions WHERE name = 'vector') THEN
                CREATE EXTENSION IF NOT EXISTS vector;
            END IF;
        END $$;
        """
    )

    # Identity tables (PRD 9.4)
    op.execute(
        """
        CREATE TABLE users (
            id UUID PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            phone TEXT,
            phone_verified BOOLEAN NOT NULL DEFAULT FALSE,
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE user_roles (
            id UUID PRIMARY KEY,
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            role TEXT NOT NULL,
            granted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE (user_id, role)
        );
        CREATE TABLE sessions (
            id UUID PRIMARY KEY,
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            refresh_token_hash TEXT NOT NULL UNIQUE,
            device_label TEXT NOT NULL DEFAULT 'web',
            revoked_at TIMESTAMPTZ,
            expires_at TIMESTAMPTZ NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE phone_verifications (
            id UUID PRIMARY KEY,
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            phone TEXT NOT NULL,
            otp_hash TEXT NOT NULL,
            verified_at TIMESTAMPTZ,
            expires_at TIMESTAMPTZ NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE addresses (
            id UUID PRIMARY KEY,
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            label TEXT NOT NULL,
            barangay TEXT NOT NULL,
            street_line TEXT NOT NULL,
            landmark TEXT NOT NULL DEFAULT '',
            lat DOUBLE PRECISION NOT NULL,
            lng DOUBLE PRECISION NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'postgis') THEN
                ALTER TABLE addresses ADD COLUMN location GEOGRAPHY(Point, 4326);
            END IF;
        END $$;
        """
    )

    # Vendors & catalog tables (PRD 9.4)
    op.execute(
        """
        CREATE TABLE vendors (
            id UUID PRIMARY KEY,
            owner_user_id UUID NOT NULL REFERENCES users(id),
            shop_name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            logo_url TEXT,
            area TEXT NOT NULL,
            address_line TEXT NOT NULL,
            lat DOUBLE PRECISION NOT NULL,
            lng DOUBLE PRECISION NOT NULL,
            hourly_capacity INT NOT NULL DEFAULT 6 CHECK (hourly_capacity > 0),
            is_local BOOLEAN NOT NULL DEFAULT TRUE,
            approval_status TEXT NOT NULL DEFAULT 'pending_review',
            reliability_score DOUBLE PRECISION NOT NULL DEFAULT 1.0,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE vendor_members (
            id UUID PRIMARY KEY,
            vendor_id UUID NOT NULL REFERENCES vendors(id) ON DELETE CASCADE,
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            role TEXT NOT NULL,
            UNIQUE (vendor_id, user_id)
        );
        CREATE TABLE vendor_hours (
            id UUID PRIMARY KEY,
            vendor_id UUID NOT NULL REFERENCES vendors(id) ON DELETE CASCADE,
            weekday SMALLINT NOT NULL CHECK (weekday BETWEEN 0 AND 6),
            open_time TIME NOT NULL,
            close_time TIME NOT NULL,
            is_closed BOOLEAN NOT NULL DEFAULT FALSE
        );
        CREATE TABLE vendor_documents (
            id UUID PRIMARY KEY,
            vendor_id UUID NOT NULL REFERENCES vendors(id) ON DELETE CASCADE,
            doc_type TEXT NOT NULL,
            file_url TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending_review',
            reviewed_by UUID REFERENCES users(id),
            reviewed_at TIMESTAMPTZ
        );
        CREATE TABLE categories (
            id UUID PRIMARY KEY,
            slug TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL
        );
        CREATE TABLE products (
            id UUID PRIMARY KEY,
            vendor_id UUID NOT NULL REFERENCES vendors(id) ON DELETE CASCADE,
            category_id UUID REFERENCES categories(id),
            category_name TEXT NOT NULL,
            name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            price_centavos BIGINT NOT NULL CHECK (price_centavos > 0),
            lead_time_minutes INT NOT NULL CHECK (lead_time_minutes >= 0),
            stock_qty INT NOT NULL DEFAULT 10 CHECK (stock_qty >= 0),
            tier TEXT NOT NULL DEFAULT 'standard',
            is_food BOOLEAN NOT NULL DEFAULT FALSE,
            allergen_info TEXT NOT NULL DEFAULT '',
            occasion_tags JSONB NOT NULL DEFAULT '[]'::jsonb,
            recipient_tags JSONB NOT NULL DEFAULT '[]'::jsonb,
            style_tags JSONB NOT NULL DEFAULT '[]'::jsonb,
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            impression_count BIGINT NOT NULL DEFAULT 0,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE INDEX ix_products_active_price ON products (is_active, price_centavos);
        CREATE INDEX ix_products_name_trgm ON products USING gin (name gin_trgm_ops);
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector') THEN
                CREATE TABLE product_embeddings (
                    product_id UUID PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
                    embedding vector(24) NOT NULL,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                );
            ELSE
                CREATE TABLE product_embeddings (
                    product_id UUID PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
                    embedding DOUBLE PRECISION[] NOT NULL,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                );
            END IF;
            IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'postgis') THEN
                ALTER TABLE vendors ADD COLUMN location GEOGRAPHY(Point, 4326);
            END IF;
        END $$;
        """
    )

    # Gifting & Intelligence tables (PRD 7.4, 9.4)
    op.execute(
        """
        CREATE TABLE gift_requests (
            id UUID PRIMARY KEY,
            buyer_id UUID REFERENCES users(id),
            occasion TEXT NOT NULL,
            relationship TEXT NOT NULL,
            age_band TEXT NOT NULL DEFAULT 'adult',
            gender_hint TEXT,
            budget_max_centavos BIGINT NOT NULL CHECK (budget_max_centavos > 0),
            delivery_area TEXT NOT NULL,
            window_start TIMESTAMPTZ NOT NULL,
            window_end TIMESTAMPTZ NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE recommendation_runs (
            id UUID PRIMARY KEY,
            gift_request_id UUID NOT NULL REFERENCES gift_requests(id) ON DELETE CASCADE,
            config_version TEXT NOT NULL,
            m1_candidate_count INT NOT NULL,
            relaxed_criteria JSONB NOT NULL DEFAULT '[]'::jsonb,
            m1_latency_ms DOUBLE PRECISION NOT NULL,
            m2_latency_ms DOUBLE PRECISION NOT NULL,
            degraded_fallback BOOLEAN NOT NULL DEFAULT FALSE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE recommendation_items (
            id UUID PRIMARY KEY,
            run_id UUID NOT NULL REFERENCES recommendation_runs(id) ON DELETE CASCADE,
            product_id UUID NOT NULL REFERENCES products(id),
            vendor_id UUID NOT NULL REFERENCES vendors(id),
            rank SMALLINT NOT NULL,
            price_centavos BIGINT NOT NULL,
            m1_score DOUBLE PRECISION NOT NULL,
            m2_score DOUBLE PRECISION NOT NULL,
            is_exploration BOOLEAN NOT NULL DEFAULT FALSE,
            explanation TEXT NOT NULL,
            clicked BOOLEAN NOT NULL DEFAULT FALSE
        );
        """
    )

    # Dispatch tables (PRD 7.5, 9.4)
    op.execute(
        """
        CREATE TABLE serviceable_zones (
            id UUID PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            base_fee_centavos BIGINT NOT NULL CHECK (base_fee_centavos >= 0),
            polygon_geojson JSONB NOT NULL,
            is_active BOOLEAN NOT NULL DEFAULT TRUE
        );
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'postgis') THEN
                ALTER TABLE serviceable_zones ADD COLUMN geom GEOGRAPHY(Polygon, 4326);
            END IF;
        END $$;
        CREATE TABLE riders (
            id UUID PRIMARY KEY,
            user_id UUID NOT NULL UNIQUE REFERENCES users(id),
            full_name TEXT NOT NULL,
            vehicle_type TEXT NOT NULL DEFAULT 'motorcycle',
            capacity_units INT NOT NULL DEFAULT 4 CHECK (capacity_units > 0),
            verification_status TEXT NOT NULL DEFAULT 'pending_docs',
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE rider_documents (
            id UUID PRIMARY KEY,
            rider_id UUID NOT NULL REFERENCES riders(id) ON DELETE CASCADE,
            doc_type TEXT NOT NULL,
            file_url TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending_docs',
            expires_at TIMESTAMPTZ
        );
        CREATE TABLE rider_shifts (
            id UUID PRIMARY KEY,
            rider_id UUID NOT NULL REFERENCES riders(id) ON DELETE CASCADE,
            status TEXT NOT NULL DEFAULT 'online',
            started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            ended_at TIMESTAMPTZ
        );
        CREATE UNIQUE INDEX uq_rider_one_active_shift
            ON rider_shifts (rider_id) WHERE ended_at IS NULL;
        CREATE TABLE rider_locations (
            id UUID NOT NULL,
            rider_id UUID NOT NULL REFERENCES riders(id) ON DELETE CASCADE,
            lat DOUBLE PRECISION NOT NULL,
            lng DOUBLE PRECISION NOT NULL,
            recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (id, recorded_at)
        ) PARTITION BY RANGE (recorded_at);
        CREATE TABLE rider_locations_default PARTITION OF rider_locations DEFAULT;
        """
    )

    # Orders & Money tables (PRD 7.5, 9.4)
    op.execute(
        """
        CREATE TABLE orders (
            id UUID PRIMARY KEY,
            order_code TEXT NOT NULL UNIQUE,
            idempotency_key TEXT NOT NULL UNIQUE,
            buyer_id UUID NOT NULL REFERENCES users(id),
            vendor_id UUID NOT NULL REFERENCES vendors(id),
            product_id UUID NOT NULL REFERENCES products(id),
            quantity INT NOT NULL DEFAULT 1 CHECK (quantity > 0),
            budget_max_centavos BIGINT,
            subtotal_centavos BIGINT NOT NULL CHECK (subtotal_centavos > 0),
            delivery_fee_centavos BIGINT NOT NULL CHECK (delivery_fee_centavos >= 0),
            service_fee_centavos BIGINT NOT NULL CHECK (service_fee_centavos >= 0),
            prepay_fee_centavos BIGINT NOT NULL DEFAULT 0 CHECK (prepay_fee_centavos >= 0),
            discount_centavos BIGINT NOT NULL DEFAULT 0 CHECK (discount_centavos >= 0),
            total_centavos BIGINT NOT NULL CHECK (total_centavos >= 0),
            payer_mode TEXT NOT NULL,
            status TEXT NOT NULL,
            window_start TIMESTAMPTZ NOT NULL,
            window_end TIMESTAMPTZ NOT NULL,
            recipient_name TEXT NOT NULL,
            recipient_address TEXT NOT NULL,
            recipient_lat DOUBLE PRECISION NOT NULL,
            recipient_lng DOUBLE PRECISION NOT NULL,
            delivery_notes TEXT NOT NULL DEFAULT '',
            is_surprise BOOLEAN NOT NULL DEFAULT FALSE,
            hide_sender_name BOOLEAN NOT NULL DEFAULT FALSE,
            gift_message TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE order_events (
            id UUID PRIMARY KEY,
            order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            from_status TEXT,
            to_status TEXT NOT NULL,
            actor_id UUID REFERENCES users(id),
            reason TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE delivery_proofs (
            id UUID PRIMARY KEY,
            order_id UUID NOT NULL UNIQUE REFERENCES orders(id) ON DELETE CASCADE,
            rider_id UUID NOT NULL REFERENCES riders(id),
            photo_url TEXT NOT NULL,
            recipient_code TEXT,
            delivered_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE delivery_assignments (
            id UUID PRIMARY KEY,
            order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            rider_id UUID NOT NULL REFERENCES riders(id),
            status TEXT NOT NULL DEFAULT 'active',
            assigned_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            completed_at TIMESTAMPTZ
        );
        CREATE UNIQUE INDEX uq_one_active_assignment_per_order
            ON delivery_assignments (order_id) WHERE status = 'active';
        CREATE TABLE dispatch_offers (
            id UUID PRIMARY KEY,
            order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            rider_id UUID NOT NULL REFERENCES riders(id),
            status TEXT NOT NULL DEFAULT 'pending',
            expires_at TIMESTAMPTZ NOT NULL,
            responded_at TIMESTAMPTZ
        );
        """
    )

    # Double-entry ledger & COD cash tables (PRD 7.5, 9.4)
    op.execute(
        """
        CREATE TABLE ledger_accounts (
            id UUID PRIMARY KEY,
            code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            account_type TEXT NOT NULL
        );
        CREATE TABLE ledger_entries (
            id UUID PRIMARY KEY,
            transaction_group_id UUID NOT NULL,
            account_id UUID NOT NULL REFERENCES ledger_accounts(id),
            order_id UUID REFERENCES orders(id),
            debit_centavos BIGINT NOT NULL DEFAULT 0 CHECK (debit_centavos >= 0),
            credit_centavos BIGINT NOT NULL DEFAULT 0 CHECK (credit_centavos >= 0),
            memo TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CHECK ((debit_centavos > 0 AND credit_centavos = 0)
                OR (credit_centavos > 0 AND debit_centavos = 0))
        );
        CREATE OR REPLACE FUNCTION check_ledger_group_balanced() RETURNS trigger AS $$
        DECLARE
            net BIGINT;
        BEGIN
            SELECT COALESCE(SUM(debit_centavos) - SUM(credit_centavos), 0)
            INTO net
            FROM ledger_entries
            WHERE transaction_group_id = NEW.transaction_group_id;
            IF net <> 0 THEN
                RAISE EXCEPTION 'Unbalanced ledger transaction group % (net=%)',
                    NEW.transaction_group_id, net;
            END IF;
            RETURN NULL;
        END;
        $$ LANGUAGE plpgsql;
        CREATE CONSTRAINT TRIGGER trg_ledger_entries_balanced
            AFTER INSERT OR UPDATE ON ledger_entries
            DEFERRABLE INITIALLY DEFERRED
            FOR EACH ROW
            EXECUTE FUNCTION check_ledger_group_balanced();
        CREATE TABLE rider_cash_balances (
            rider_id UUID PRIMARY KEY REFERENCES riders(id),
            balance_centavos BIGINT NOT NULL DEFAULT 0 CHECK (balance_centavos >= 0),
            carry_cap_centavos BIGINT NOT NULL DEFAULT 500000,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE cod_collections (
            id UUID PRIMARY KEY,
            order_id UUID NOT NULL UNIQUE REFERENCES orders(id),
            rider_id UUID NOT NULL REFERENCES riders(id),
            amount_centavos BIGINT NOT NULL CHECK (amount_centavos >= 0),
            fee_waived BOOLEAN NOT NULL DEFAULT FALSE,
            collected_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE cash_remittances (
            id UUID PRIMARY KEY,
            rider_id UUID NOT NULL REFERENCES riders(id),
            expected_centavos BIGINT NOT NULL,
            remitted_centavos BIGINT NOT NULL,
            variance_centavos BIGINT NOT NULL,
            reconciled_by UUID REFERENCES users(id),
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE payouts (
            id UUID PRIMARY KEY,
            vendor_id UUID NOT NULL REFERENCES vendors(id),
            period_label TEXT NOT NULL,
            gross_centavos BIGINT NOT NULL,
            commission_centavos BIGINT NOT NULL,
            net_centavos BIGINT NOT NULL,
            status TEXT NOT NULL DEFAULT 'scheduled',
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE buyer_cod_strikes (
            id UUID PRIMARY KEY,
            buyer_id UUID NOT NULL REFERENCES users(id),
            order_id UUID NOT NULL REFERENCES orders(id),
            reason TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        """
    )

    # Platform, Jobs, Notifications, Audit Log (PRD 9.3, 9.4)
    op.execute(
        """
        CREATE TABLE config_versions (
            id UUID PRIMARY KEY,
            version_tag TEXT NOT NULL UNIQUE,
            payload JSONB NOT NULL,
            created_by UUID REFERENCES users(id),
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE feature_flags (
            key TEXT PRIMARY KEY,
            enabled BOOLEAN NOT NULL DEFAULT FALSE,
            payload JSONB NOT NULL DEFAULT '{}'::jsonb,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE jobs (
            id UUID PRIMARY KEY,
            job_type TEXT NOT NULL,
            payload JSONB NOT NULL,
            dedupe_key TEXT UNIQUE,
            status TEXT NOT NULL DEFAULT 'queued',
            attempts INT NOT NULL DEFAULT 0,
            run_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            locked_at TIMESTAMPTZ,
            last_error TEXT
        );
        CREATE INDEX ix_jobs_poll ON jobs (status, run_at);
        CREATE TABLE notifications (
            id UUID PRIMARY KEY,
            user_id UUID NOT NULL REFERENCES users(id),
            channel TEXT NOT NULL,
            template TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'queued',
            payload JSONB NOT NULL DEFAULT '{}'::jsonb,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE audit_log (
            id UUID PRIMARY KEY,
            actor_id UUID REFERENCES users(id),
            action TEXT NOT NULL,
            target_type TEXT NOT NULL,
            target_id TEXT NOT NULL,
            before_state JSONB,
            after_state JSONB,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE TABLE consents (
            id UUID PRIMARY KEY,
            user_id UUID NOT NULL REFERENCES users(id),
            purpose TEXT NOT NULL,
            granted BOOLEAN NOT NULL,
            recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        """
    )

    # Defense-in-depth Row-Level Security (PRD 7.1, 9.3)
    op.execute(
        """
        ALTER TABLE products ENABLE ROW LEVEL SECURITY;
        CREATE POLICY products_public_read ON products FOR SELECT USING (is_active = TRUE);
        CREATE POLICY products_vendor_manage ON products
            USING (
                current_setting('app.current_roles', true) LIKE '%ops_admin%'
                OR current_setting('app.current_roles', true) LIKE '%super_admin%'
                OR vendor_id IN (
                    SELECT id FROM vendors
                    WHERE owner_user_id::text = current_setting('app.current_user_id', true)
                )
            );
        ALTER TABLE rider_shifts ENABLE ROW LEVEL SECURITY;
        CREATE POLICY rider_shifts_isolation ON rider_shifts
            USING (
                current_setting('app.current_roles', true) LIKE '%ops_admin%'
                OR current_setting('app.current_roles', true) LIKE '%super_admin%'
                OR rider_id IN (
                    SELECT id FROM riders
                    WHERE user_id::text = current_setting('app.current_user_id', true)
                )
            );
        """
    )


def downgrade() -> None:
    for table in [
        "consents",
        "audit_log",
        "notifications",
        "jobs",
        "feature_flags",
        "config_versions",
        "buyer_cod_strikes",
        "payouts",
        "cash_remittances",
        "cod_collections",
        "rider_cash_balances",
        "ledger_entries",
        "ledger_accounts",
        "dispatch_offers",
        "delivery_assignments",
        "delivery_proofs",
        "order_events",
        "orders",
        "rider_locations",
        "rider_shifts",
        "rider_documents",
        "riders",
        "serviceable_zones",
        "recommendation_items",
        "recommendation_runs",
        "gift_requests",
        "product_embeddings",
        "products",
        "categories",
        "vendor_documents",
        "vendor_hours",
        "vendor_members",
        "vendors",
        "addresses",
        "phone_verifications",
        "sessions",
        "user_roles",
        "users",
    ]:
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
    op.execute("DROP FUNCTION IF EXISTS check_ledger_group_balanced() CASCADE")

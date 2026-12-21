"""Provision least-privilege PostgreSQL roles for each ZIPPO microservice.

Runs right after `alembic upgrade head` inside the one-shot `migrate` container using the
admin `zippo` owner connection. Safe and idempotent on both fresh and existing databases.
"""

from __future__ import annotations

import os
import sys

import psycopg
from psycopg import sql


def _normalize_dsn(raw_url: str) -> str:
    return raw_url.replace("postgresql+psycopg://", "postgresql://", 1)


def _require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    if "replace" in value.lower():
        raise RuntimeError(f"Replace placeholder value for {name}")
    return value


def _ensure_role(cur: psycopg.Cursor[object], role: str, password: str) -> None:
    cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
    if cur.fetchone() is None:
        cur.execute(
            sql.SQL(
                "CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION"
            ).format(sql.Identifier(role), sql.Literal(password))
        )
    else:
        cur.execute(
            sql.SQL(
                "ALTER ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION"
            ).format(sql.Identifier(role), sql.Literal(password))
        )


def _apply_grants(
    cur: psycopg.Cursor[object],
    *,
    role: str,
    allow_schemas: tuple[str, ...],
    deny_schemas: tuple[str, ...],
    search_path: str,
) -> None:
    role_id = sql.Identifier(role)

    # Disallow creating objects in public or any service schema.
    for schema in (*allow_schemas, *deny_schemas, "public"):
        cur.execute(sql.SQL("REVOKE CREATE ON SCHEMA {} FROM {}").format(
            sql.Identifier(schema), role_id
        ))

    for schema in deny_schemas:
        schema_id = sql.Identifier(schema)
        cur.execute(sql.SQL("REVOKE ALL ON SCHEMA {} FROM {}").format(schema_id, role_id))
        cur.execute(
            sql.SQL("REVOKE ALL ON ALL TABLES IN SCHEMA {} FROM {}").format(schema_id, role_id)
        )
        cur.execute(
            sql.SQL("REVOKE ALL ON ALL SEQUENCES IN SCHEMA {} FROM {}").format(schema_id, role_id)
        )

    cur.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(role_id))
    for schema in allow_schemas:
        schema_id = sql.Identifier(schema)
        cur.execute(sql.SQL("GRANT USAGE ON SCHEMA {} TO {}").format(schema_id, role_id))
        cur.execute(
            sql.SQL("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {} TO {}").format(
                schema_id, role_id
            )
        )
        cur.execute(
            sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA {} TO {}").format(
                schema_id, role_id
            )
        )
        cur.execute(
            sql.SQL(
                "ALTER DEFAULT PRIVILEGES IN SCHEMA {} "
                "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {}"
            ).format(schema_id, role_id)
        )
        cur.execute(
            sql.SQL(
                "ALTER DEFAULT PRIVILEGES IN SCHEMA {} "
                "GRANT USAGE, SELECT ON SEQUENCES TO {}"
            ).format(schema_id, role_id)
        )

    path_sql = sql.SQL(", ").join(sql.Identifier(part.strip()) for part in search_path.split(","))
    cur.execute(sql.SQL("ALTER ROLE {} SET search_path TO {}").format(role_id, path_sql))


def provision_service_roles() -> None:
    admin_url = _normalize_dsn(_require_env("ZIPPO_DATABASE_URL"))
    role_specs = (
        (
            "zippo_core",
            _require_env("CORE_DB_PASSWORD"),
            ("core", "worker"),
            ("mobility",),
            "core,worker,public",
        ),
        (
            "zippo_mobility",
            _require_env("MOBILITY_DB_PASSWORD"),
            ("mobility", "worker"),
            ("core",),
            "mobility,worker,public",
        ),
        (
            "zippo_worker",
            _require_env("WORKER_DB_PASSWORD"),
            ("worker",),
            ("core", "mobility"),
            "worker,public",
        ),
    )

    with psycopg.connect(admin_url, autocommit=False) as conn:
        with conn.cursor() as cur:
            # Lock down default PUBLIC privileges on service schemas first.
            for schema in ("core", "mobility", "worker"):
                cur.execute(sql.SQL("REVOKE ALL ON SCHEMA {} FROM PUBLIC").format(
                    sql.Identifier(schema)
                ))
            for role, password, allow_schemas, deny_schemas, search_path in role_specs:
                _ensure_role(cur, role, password)
                _apply_grants(
                    cur,
                    role=role,
                    allow_schemas=allow_schemas,
                    deny_schemas=deny_schemas,
                    search_path=search_path,
                )
        conn.commit()
    print("Provisioned least-privilege roles: zippo_core, zippo_mobility, zippo_worker")


if __name__ == "__main__":
    try:
        provision_service_roles()
    except Exception as exc:
        print(f"Role provisioning failed: {exc}", file=sys.stderr)
        sys.exit(1)

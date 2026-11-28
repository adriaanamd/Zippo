#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$REPO_ROOT/zippo-backend"

export ZIPPO_DATABASE_URL="${ZIPPO_DATABASE_URL:-postgresql+psycopg://zippo:zippo@localhost:5432/zippo}"

echo "[zippo-db] Using local PostgreSQL at localhost:5432."

if [[ -x "$BACKEND_DIR/.venv/bin/alembic" ]]; then
  echo "[zippo-db] Running Alembic migrations..."
  (cd "$BACKEND_DIR" && .venv/bin/alembic upgrade head)
fi

if [[ -x "$BACKEND_DIR/.venv/bin/python" ]]; then
  echo "[zippo-db] Seeding catalog directly into PostgreSQL (host-side)..."
  (cd "$BACKEND_DIR" && .venv/bin/python -m zippo.seed)
fi

echo "[zippo-db] Database ready."

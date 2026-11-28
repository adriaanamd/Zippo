#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="$REPO_ROOT/zippo-backend/docker-compose.yml"
BACKEND_DIR="$REPO_ROOT/zippo-backend"

echo "[zippo-db] Starting PostgreSQL (PostGIS + pgvector) container..."
docker compose -f "$COMPOSE_FILE" up -d --build postgres

echo "[zippo-db] Waiting for PostgreSQL healthcheck..."
for _ in $(seq 1 30); do
  CID="$(docker compose -f "$COMPOSE_FILE" ps -q postgres || true)"
  if [[ -n "$CID" ]] && [[ "$(docker inspect --format '{{.State.Health.Status}}' "$CID" 2>/dev/null || true)" == "healthy" ]]; then
    echo "[zippo-db] PostgreSQL is healthy on localhost:5432."
    break
  fi
  sleep 1
done

export ZIPPO_DATABASE_URL="${ZIPPO_DATABASE_URL:-postgresql+psycopg://zippo:zippo@localhost:5432/zippo}"

if [[ -x "$BACKEND_DIR/.venv/bin/alembic" ]]; then
  echo "[zippo-db] Running Alembic migrations..."
  (cd "$BACKEND_DIR" && .venv/bin/alembic upgrade head)
fi

if [[ -x "$BACKEND_DIR/.venv/bin/python" ]]; then
  echo "[zippo-db] Seeding Olongapo City staging data (idempotent)..."
  (cd "$BACKEND_DIR" && .venv/bin/python -m zippo.seed)
fi

echo "[zippo-db] Database ready."

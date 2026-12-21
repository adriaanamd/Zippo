# ZIPPO Backend Architecture (Physical 3-Service Microservices)

The old modular monolith (`src/zippo/` and `zippo.main:app`) has been **completely removed**. ZIPPO's backend is now physically split into independent Python packages and Docker images behind a Caddy API gateway, sharing one PostgreSQL 17 instance (`pgvector` + `PostGIS`) with isolated per-service schemas:

```text
zippo-backend/
├── packages/
│   └── zippo-shared/          # Shared kernel: config, auth/JWT, pricing, DTOs, HTTP clients, outbox
├── services/
│   ├── core-api/              # identity, catalog, orders, cash, admin (port 8001, schema: core)
│   ├── mobility-api/          # intelligence M1/M2/M3, dispatch        (port 8002, schema: mobility)
│   └── worker/                # notifications, SKIP LOCKED jobs, outbox relay, sweeps (schema: worker)
├── database/                  # Postgres 17 Dockerfile, Alembic migrations, seed.py
├── deploy/                    # Caddyfiles, compose.production.yml, swap script, S3 CloudFormation
├── docker-compose.yml         # Local 3-service stack + Caddy gateway + auto-seed
└── tests/                     # Unit, API, E2E (via tests/service_harness.py), and infra tests
```

## Service Isolation Guarantees

1. **Zero cross-service Python imports**:
   - `core-api` imports only `core_api` and `zippo_shared`.
   - `mobility-api` imports only `mobility_api` and `zippo_shared`.
   - `worker` imports only `worker_service` and `zippo_shared`.
2. **PostgreSQL schema isolation (`ZIPPO_DB_SEARCH_PATH`)**:
   - `core-api`: `core,worker,public` (`mobility` schema is **not** in its search path).
   - `mobility-api`: `mobility,worker,public` (`core` schema is **not** in its search path).
   - `worker`: `worker,public` (neither `core` nor `mobility` is in its search path).
3. **Internal HTTP (`httpx`) + Transactional Outbox**:
   - `core-api` ↔ `mobility-api` communicate over `/internal/v1/*` protected by constant-time `X-Internal-Service-Key` verification (blocked publicly by Caddy with HTTP `403`).
   - Domain events persist to `worker.outbox_events` and are drained by `worker` using `FOR UPDATE SKIP LOCKED` with zero extra broker container (no Redis/RabbitMQ RAM tax).
   - `worker` triggers periodic vendor-order expiry on `core-api` and dispatch/late-risk sweeps on `mobility-api` over internal HTTP.

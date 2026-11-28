# ZIPPO Backend Architecture (Hexagonal Modular Monolith)

## Architectural Style

ZIPPO uses a **Domain-Driven Design (DDD) Hexagonal Modular Monolith** in FastAPI (`zippo-backend/`):

1. **Bounded Context Isolation**: Each domain (`identity`, `catalog`, `intelligence`, `dispatch`, `orders`, `cash`, `notifications`, `admin`) owns its domain entities, ports, application services, SQLAlchemy persistence adapters, and FastAPI HTTP/SSE routers.
2. **Hexagonal Dependency Direction**:
   - `domain/` depends only on Python stdlib and `zippo.shared.domain`.
   - `application/` orchestrates use cases against `Protocol` outbound ports (`*Repository`, `TravelTimeProvider`, `CodRiskChecker`, `SmsOtpSender`, `JobQueuePort`, `EventPublisher`).
   - `infrastructure/` implements outbound adapters (SQLAlchemy async repositories, Argon2id/JWT security, `RoadFactorTravelTimeAdapter`, Postgres `FOR UPDATE SKIP LOCKED` queue).
   - `presentation/` (or `router.py`) adapts FastAPI HTTP & SSE requests into application commands/queries with role-based access control and PostgreSQL RLS session variables (`app.current_user_id`, `app.current_roles`).
3. **PostgreSQL-Only Runtime (PRD 9.3)**:
   - UUIDv7 primary keys, UTC `timestamptz`, integer centavos (`BIGINT`).
   - Alembic migration `0001_initial_schema.py` provisions PostGIS, `pgvector`, `pg_trgm`, deferred double-entry balance trigger (`trg_ledger_entries_balanced`), partial unique indexes for one active shift per rider and one active assignment per order, `FOR UPDATE SKIP LOCKED` jobs, and RLS policies.

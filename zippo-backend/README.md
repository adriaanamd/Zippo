# ZIPPO Backend

FastAPI backend for **ZIPPO** (*Zip your pick. We make it quick.*), structured as a **Domain-Driven Hexagonal Modular Monolith** backed strictly by PostgreSQL (PRD v1.0).

## Bounded Contexts (`src/zippo/modules/`)

- `identity`: Users, multi-role RBAC (`buyer`, `vendor_owner`, `vendor_staff`, `rider`, `ops_admin`, `super_admin`), Argon2id password/OTP hashing, rotating refresh tokens, saved pin-drop addresses.
- `catalog`: Vendors, operating hours, onboarding documents, products with mandatory food allergen validation, 24-dim feature vectors, and `products.csv` bulk import.
- `intelligence`:
  - **M1**: SQL-first + in-memory budget-safe Gift Intelligence Filter (never relaxes `price <= budget_max`).
  - **M2**: Content-based cosine similarity recommender with fairness constraints (min 2 vendors & 2 categories, exposure boost, ε exploration slot).
  - **M3**: Delivery Optimizer using `TravelTimeProvider` port, promise-time feasibility, pre-pickup cash stop modeling, and fairness tie-breaks.
- `dispatch`: Riders, verification documents, non-overlapping shifts, live GPS pings, polygon serviceable zones, 45s cascading dispatch offers, and late-risk slack alerts.
- `orders`: 15-state server-side order state machine, immutable `order_events`, idempotency keys, gift messages (max 300 chars), delivery proofs (4-digit code suppressed on surprises), and SSE tracking stream with post-pickup location privacy.
- `cash`: COD-only double-entry balanced ledger, rider carry cap (₱5,000), SLA-miss delivery-fee waiver, shift remittance variance tracking, vendor payout statements, and buyer COD strike limits.
- `notifications`: Transactional alerts, vendor escalation (`push -> sms -> ops_call`), opt-out consent checks, and Postgres `FOR UPDATE SKIP LOCKED` background job worker.
- `admin`: Immutable actor + before/after audit log, config versioning, feature flags, North Star & vendor exposure Gini metrics, manual dispatch override, and onboarding approvals.

## Local Development

```bash
cd zippo-backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -e ".[dev]"
uvicorn zippo.main:app --reload
```

Run tests and linter:

```bash
pytest -q
ruff check src tests alembic
```

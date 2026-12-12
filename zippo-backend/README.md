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

## Portfolio Demo Deployment

The deployment scaffold targets the low-cost portfolio setup in the [deployment plan](../zippo-docs/app-documentation/portfolio-deployment-plan.md): Vercel serves the Next.js app, and one Lightsail VM runs FastAPI, the worker, PostgreSQL, and Caddy. Use synthetic demo data only. This single VM has no high availability or managed database backups.

The production stack is separate from `docker-compose.yml`, which remains for local development. It keeps PostgreSQL and FastAPI ports private to Docker and publishes only Caddy on ports 80 and 443. Caddy obtains and renews the API domain's HTTPS certificate automatically; DNS must point to the VM and inbound TCP ports 80/443 must be allowed.

### Prepare the Lightsail VM

1. Create a Linux VM in Singapore, attach a static IP, and point `api.<your-domain>` to it. Allow inbound TCP 80 and 443; restrict SSH to your own IP. Do not open ports 5432 or 8000.
2. Install Docker Engine and the Docker Compose plugin, then clone this repository onto the VM.
3. From `zippo-backend/`, copy the [production environment template](deploy/production.env.example) to `.env.production`. Set the API domain and certificate email. Generate fresh secrets with `openssl rand -hex 32` and replace all three placeholder values: `POSTGRES_PASSWORD`, `ZIPPO_API_KEY`, and `ZIPPO_JWT_SECRET_KEY`. The database password is used in a connection URL, so keep it hexadecimal as shown by that command.
4. Restrict the environment file and start the stack:

   ```bash
   chmod 600 .env.production
   ./deploy/deploy-production.sh
   ./deploy/check-production.sh
   ```

   The rollout script validates the Compose configuration, builds the backend images, runs migrations before starting the API, and starts the services. The HTTPS check waits for `https://<ZIPPO_API_DOMAIN>/health` to respond.

### Seed the showcase

After the stack is healthy, create the synthetic demo catalog and role accounts once:

```bash
docker compose --env-file .env.production -f deploy/compose.production.yml \
  exec -T api python -m zippo.seed
```

The seed data uses public demo passwords and synthetic identities. Keep it disposable; never put real customer, vendor, rider, address, order, payment, SMS, or email data in this showcase.

### Connect Vercel

Set the Vercel project root to `zippo-frontend` and add these production environment variables:

```text
ZIPPO_BACKEND_URL=https://api.<your-domain>
ZIPPO_API_KEY=<the same fresh key set on the backend>
```

Set `ZIPPO_BACKEND_URL` without a trailing slash. The App Router proxy injects `ZIPPO_API_KEY` on the server and returns a clear 503 if it is missing; do not rename it with a `NEXT_PUBLIC_` prefix. The committed `vercel.json` places functions in Singapore (`sin1`).

The tracking and rider event handlers currently emit one snapshot and close the SSE response. If they become long-lived streams, revisit Vercel function duration and streaming behavior before deployment.

### Update and inspect the demo

Pull the desired revision, then run `./deploy/deploy-production.sh` again from `zippo-backend/`. Inspect service output with:

```bash
docker compose --env-file .env.production -f deploy/compose.production.yml \
  logs --tail=100 -f api worker postgres caddy
```

PostgreSQL, uploads, and Caddy certificates use named volumes. To stop the production stack while keeping those volumes, run:

```bash
docker compose --env-file .env.production -f deploy/compose.production.yml down
```

Adding `-v` to that command deletes the database, uploads, and certificate volumes. When the demo is no longer needed, delete the Lightsail instance and any leftover static IPs, snapshots, or disks in the AWS console as described in the deployment plan.

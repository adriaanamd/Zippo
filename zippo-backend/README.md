# ZIPPO Backend

FastAPI backend for **ZIPPO** (*Zip your pick. We make it quick.*), physically split into **3 independent microservices** (`services/core-api`, `services/mobility-api`, `services/worker`) plus `packages/zippo-shared` and `database/` behind a **Caddy API gateway** — the legacy modular monolith has been removed.

## Physical Service Layout

- **`packages/zippo-shared/`**: shared config, JWT/RBAC auth, pure cross-service DTOs/enums, delivery fee math, typed `httpx` clients, and PostgreSQL transactional outbox (`worker.outbox_events`).
- **`services/core-api/`** (`core_api.main:app`, port `8001`, schema `core`): `identity`, `catalog`, `orders`, `cash`, `admin`.
- **`services/mobility-api/`** (`mobility_api.main:app`, port `8002`, schema `mobility`): `intelligence`, `dispatch`.
- **`services/worker/`** (`python -m worker_service.main`, schema `worker`): `notifications`, `FOR UPDATE SKIP LOCKED` job queue, outbox relay, and HTTP sweep scheduler.
- **`database/`**: PostgreSQL 17 (`pgvector` + `PostGIS`) Dockerfile, Alembic migrations (`0001`–`0007`), and idempotent `seed.py`.
- **`gateway`** (`Caddy`): public API gateway on port `8000` (local) / `80` & `443` (Lightsail). Blocks `/internal/*` with HTTP `403`.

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

## Local Development (Docker 3-Service Stack + Auto-Seed)

```bash
cd zippo-backend
docker compose up --build
```

- Gateway API: `http://localhost:8000` (`/health`, `/health/mobility`, `/v1/*`)
- Core API (direct debug): `http://localhost:8001`
- Mobility API (direct debug): `http://localhost:8002`
- Automatic migration, least-privilege role provisioning (`zippo_core`, `zippo_mobility`, `zippo_worker`), and idempotent seeding run via the `migrate` init container (`ZIPPO_AUTO_SEED=true` by default; set `ZIPPO_AUTO_SEED=false` to skip).

To install packages and run checks locally without Docker:

```bash
cd zippo-backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -e ./packages/zippo-shared -e ./services/core-api -e ./services/mobility-api -e ./services/worker
pip install "alembic>=1.14.0" "aiosqlite>=0.20.0" "pytest>=8.3.0" "pytest-asyncio>=0.24.0" "PyYAML>=6.0.2" "ruff>=0.8.0"
ruff check packages services database tests
pytest -q
```

## Portfolio Demo Deployment

The deployment scaffold targets the low-cost portfolio setup in the [deployment plan](../zippo-docs/app-documentation/portfolio-deployment-plan.md): Vercel serves the Next.js app, one Lightsail VM runs Caddy, `core-api`, `mobility-api`, `worker`, and PostgreSQL, and a private Amazon S3 bucket stores uploads. Use synthetic demo data only. This single VM has no high availability or managed database backups.

The production stack is separate from `docker-compose.yml`, which remains for local development. It keeps PostgreSQL, `core-api`, `mobility-api`, and `worker` private to Docker and publishes only Caddy on ports 80 and 443. Caddy 2.10.1 or newer obtains and renews a public HTTPS certificate for the Lightsail static IPv4 using Let's Encrypt's `shortlived` profile. These certificates last 160 hours; keep inbound TCP ports 80 and 443 reachable so Caddy can renew them.

S3 uses the Standard class, blocks all public access, uses S3-managed encryption, and expires demo uploads after 180 days by default. The [bucket template](deploy/s3-bucket.yml) lets you change or disable expiration. The backend handles uploads and reads through its API; the browser never receives AWS credentials. S3 charges depend on stored data, requests, and data transfer, so check the [current S3 pricing](https://aws.amazon.com/s3/pricing/) for your region and usage.

The AWS runtime resources are one Lightsail VM and one S3 bucket. IAM supplies a restricted app key, CloudFormation manages the bucket, and AWS Budgets sends cost alerts. No domain or DNS record is required; Caddy obtains HTTPS certificates for the static IPv4 through ACME.

### Prepare the Lightsail VM ($7/month IPv4 + 2 GB swap + S3 ON)

1. Create a Linux VM (1 GB RAM, 2 vCPU, 40 GB SSD, **$7/month** IPv4) in Singapore and attach a static IP. Set `ZIPPO_API_DOMAIN` to that public IPv4. Allow inbound TCP 80 and 443; restrict SSH to your own IP. Do not open ports 5432, 8000, 8001, or 8002.
2. Create the S3 bucket from this repository or your admin computer, using an AWS identity allowed to deploy CloudFormation:

   ```bash
   aws cloudformation deploy \
     --region ap-southeast-1 \
     --stack-name zippo-demo-uploads \
     --template-file zippo-backend/deploy/s3-bucket.yml \
     --parameter-overrides BucketName=zippo-demo-uploads-your-unique-id EnableS3Bucket=true UploadExpiryDays=180
   ```

   `UploadExpiryDays=0` retains uploads; the default 180 deletes old synthetic demo files. The bucket stays private, has public access blocked, and uses S3-managed encryption.
3. Create a dedicated IAM user for the application. Attach [s3-upload-policy.example.json](deploy/s3-upload-policy.example.json) after replacing the bucket name. It grants `GetObject` and `PutObject` under `zippo/*`, plus `ListBucket` limited to that prefix for migrations; do not use your AWS account credentials. Create an access key for that user. A Lightsail instance does not provide an EC2 instance profile for an Amazon S3 bucket; these keys are long-term secrets and should be kept private and rotated. [Lightsail IAM guidance](https://docs.aws.amazon.com/lightsail/latest/userguide/security_iam_service-with-iam.html), [S3 public access guidance](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html)
4. Install Docker Engine and the Docker Compose plugin, clone this repository onto the VM, and configure the 2 GB swapfile:

   ```bash
   sudo ./deploy/setup-lightsail-swap.sh
   ```

5. From `zippo-backend/`, copy the [production environment template](deploy/production.env.example) to `.env.production`. Set `ZIPPO_API_DOMAIN` to the Lightsail static IPv4 and `ZIPPO_ACME_EMAIL` to an email you monitor. Generate fresh secrets with `openssl rand -hex 32` and replace `POSTGRES_PASSWORD`, `CORE_DB_PASSWORD`, `MOBILITY_DB_PASSWORD`, `WORKER_DB_PASSWORD`, `ZIPPO_API_KEY`, `ZIPPO_JWT_SECRET_KEY`, and `ZIPPO_INTERNAL_SERVICE_KEY`. Keep the database password hexadecimal because it is used in a connection URL. Keep `ZIPPO_S3_ENABLED=true` and fill in the S3 bucket name and access key values.
6. Restrict the environment file and start the stack:

   ```bash
   chmod 600 .env.production
   ./deploy/deploy-production.sh
   ./deploy/check-production.sh
   ```

   The rollout script validates the Compose configuration, builds the images, runs migrations and least-privilege role provisioning via `migrate`, and starts `postgres`, `core-api`, `mobility-api`, `worker`, and `caddy`. The HTTPS check verifies `/health`, `/health/mobility`, and confirms `/internal/v1/config/active` returns HTTP `403`.

To disable S3 use for the app while preserving uploaded files, run `./deploy/migrate-s3-uploads-to-local.sh` while S3 is still enabled, then set `ZIPPO_S3_ENABLED=false` and redeploy. New uploads use the local persistent volume. An S3 bucket with retained objects continues to incur storage charges even after app requests stop.

### Seed the showcase

After the stack is healthy, create the synthetic demo catalog and role accounts once:

```bash
docker compose --env-file .env.production -f deploy/compose.production.yml \
  run --rm migrate python seed.py
```

The seed data uses public demo passwords and synthetic identities. Keep it disposable; never put real customer, vendor, rider, address, order, payment, SMS, or email data in this showcase.

### Connect Vercel

Set the Vercel project root to `zippo-frontend` and add these production environment variables:

```text
ZIPPO_BACKEND_URL=https://<lightsail-static-ip>
ZIPPO_API_KEY=<the same fresh key set on the backend>
```

Set `ZIPPO_BACKEND_URL` without a trailing slash. The App Router proxy injects `ZIPPO_API_KEY` on the server and returns a clear 503 if it is missing; do not rename it with a `NEXT_PUBLIC_` prefix. The committed `vercel.json` places functions in Singapore (`sin1`).

The tracking and rider event handlers currently emit one snapshot and close the SSE response. If they become long-lived streams, revisit Vercel function duration and streaming behavior before deployment.

### Disable services independently

| Service | How to disable | What continues to cost |
| --- | --- | --- |
| S3 storage integration | Set `ZIPPO_S3_ENABLED=false`, then redeploy. To remove the bucket, empty it and update the CloudFormation stack with `EnableS3Bucket=false`. | Objects left in S3 keep accruing storage charges until expired or deleted. |
| Worker | Stop it with `docker compose --env-file .env.production -f deploy/compose.production.yml stop worker`, remove `worker` from `COMPOSE_PROFILES`, then rerun `./deploy/deploy-production.sh`. Add the profile back to re-enable it. | The Lightsail VM keeps its normal charge; the worker has no separate AWS resource. |
| Service container | Run `docker compose --env-file .env.production -f deploy/compose.production.yml stop core-api` (or `mobility-api` / `postgres` / `caddy`); use `start` with that service name to re-enable it. | The Lightsail VM continues to incur its normal charge. Dependent app features will be unavailable. |
| Lightsail stack | `docker compose --env-file .env.production -f deploy/compose.production.yml down` stops containers. Delete the Lightsail instance to stop its compute charge. | A retained S3 bucket and objects are independent and keep their own usage charges. |
| IAM app access key | After turning off S3 integration, deactivate or delete the app user's access key in IAM. Create a new key and update `.env.production` to re-enable S3. | IAM users and keys have no recurring compute charge. |
| CloudFormation stack | Turn off S3 integration, export any data you want to keep, and empty the bucket; then delete the stack or update it with `EnableS3Bucket=false`. | CloudFormation only manages the bucket; it is not a running server. |
| Budget alerts | Disable or delete the budget in AWS Billing and Cost Management. | Budgets do not stop or delete running resources. |

The Caddy, `core-api`, `mobility-api`, `worker`, and PostgreSQL containers share one Lightsail VM. They can be stopped individually with Docker Compose, but stopping a dependency makes the connected app features unavailable. Stopping containers does not stop Lightsail billing.

### Update and inspect the demo

Pull the desired revision, then run `./deploy/deploy-production.sh` again from `zippo-backend/`. Inspect service output with:

```bash
docker compose --env-file .env.production -f deploy/compose.production.yml \
  logs --tail=100 -f core-api mobility-api worker postgres caddy
```

PostgreSQL, uploads, and Caddy certificates use named volumes. To stop the production stack while keeping those volumes, run:

```bash
docker compose --env-file .env.production -f deploy/compose.production.yml down
```

Adding `-v` to that command deletes the database, uploads, and certificate volumes. When the demo is no longer needed, delete the Lightsail instance and any leftover static IPs, snapshots, or disks in the AWS console as described in the deployment plan.

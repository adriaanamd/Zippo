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

The deployment scaffold targets the low-cost portfolio setup in the [deployment plan](../zippo-docs/app-documentation/portfolio-deployment-plan.md): Vercel serves the Next.js app, one Lightsail VM runs FastAPI, the worker, PostgreSQL, and Caddy, and a private Amazon S3 bucket stores uploads. Use synthetic demo data only. This single VM has no high availability or managed database backups.

The production stack is separate from `docker-compose.yml`, which remains for local development. It keeps PostgreSQL and FastAPI ports private to Docker and publishes only Caddy on ports 80 and 443. Caddy obtains and renews the API domain's HTTPS certificate automatically; DNS must point to the VM and inbound TCP ports 80/443 must be allowed.

S3 uses the Standard class, blocks all public access, uses S3-managed encryption, and expires demo uploads after 180 days by default. The [bucket template](deploy/s3-bucket.yml) lets you change or disable expiration. The backend handles uploads and reads through its API; the browser never receives AWS credentials. S3 charges depend on stored data, requests, and data transfer, so check the [current S3 pricing](https://aws.amazon.com/s3/pricing/) for your region and usage.

The AWS runtime resources are one Lightsail VM and one S3 bucket. IAM supplies a restricted app key, CloudFormation manages the bucket, and AWS Budgets sends cost alerts. DNS remains with your domain provider; Caddy obtains HTTPS certificates through ACME.

### Prepare the Lightsail VM

1. Create a Linux VM in Singapore, attach a static IP, and point `api.<your-domain>` to it. Allow inbound TCP 80 and 443; restrict SSH to your own IP. Do not open ports 5432 or 8000.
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
4. Install Docker Engine and the Docker Compose plugin, then clone this repository onto the VM.
5. From `zippo-backend/`, copy the [production environment template](deploy/production.env.example) to `.env.production`. Set the API domain and certificate email. Generate fresh secrets with `openssl rand -hex 32` and replace `POSTGRES_PASSWORD`, `ZIPPO_API_KEY`, and `ZIPPO_JWT_SECRET_KEY`. The database password is used in a connection URL, so keep it hexadecimal as shown by that command. Also set the S3 bucket name and access key values.
6. Restrict the environment file and start the stack:

   ```bash
   chmod 600 .env.production
   ./deploy/deploy-production.sh
   ./deploy/check-production.sh
   ```

   The rollout script validates the Compose configuration, builds the backend images, runs migrations before starting the API, and starts the services. `COMPOSE_PROFILES=worker` enables the worker by default. The HTTPS check waits for `https://<ZIPPO_API_DOMAIN>/health` to respond.

To disable S3 use for the app while preserving uploaded files, run `./deploy/migrate-s3-uploads-to-local.sh` while S3 is still enabled, then set `ZIPPO_S3_ENABLED=false` and redeploy. New uploads use the local persistent volume. An S3 bucket with retained objects continues to incur storage charges even after app requests stop.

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

### Disable services independently

| Service | How to disable | What continues to cost |
| --- | --- | --- |
| S3 storage integration | Set `ZIPPO_S3_ENABLED=false`, then redeploy. To remove the bucket, empty it and update the CloudFormation stack with `EnableS3Bucket=false`. | Objects left in S3 keep accruing storage charges until expired or deleted. |
| Worker | Stop it with `docker compose --env-file .env.production -f deploy/compose.production.yml stop worker`, remove `worker` from `COMPOSE_PROFILES`, then rerun `./deploy/deploy-production.sh`. Add the profile back to re-enable it. | The Lightsail VM keeps its normal charge; the worker has no separate AWS resource. |
| API, PostgreSQL, or Caddy container | Run `docker compose --env-file .env.production -f deploy/compose.production.yml stop api` (or `postgres` / `caddy`); use `start` with that service name to re-enable it. | The Lightsail VM continues to incur its normal charge. Dependent app features will be unavailable. |
| Lightsail stack | `docker compose --env-file .env.production -f deploy/compose.production.yml down` stops containers. Delete the Lightsail instance to stop its compute charge. | A retained S3 bucket and objects are independent and keep their own usage charges. |
| IAM app access key | After turning off S3 integration, deactivate or delete the app user's access key in IAM. Create a new key and update `.env.production` to re-enable S3. | IAM users and keys have no recurring compute charge. |
| CloudFormation stack | Turn off S3 integration, export any data you want to keep, and empty the bucket; then delete the stack or update it with `EnableS3Bucket=false`. | CloudFormation only manages the bucket; it is not a running server. |
| Budget alerts | Disable or delete the budget in AWS Billing and Cost Management. | Budgets do not stop or delete running resources. |

The API, Caddy, worker, and PostgreSQL containers share one Lightsail VM. They can be stopped individually with Docker Compose, but stopping a dependency makes the connected app features unavailable. Stopping containers does not stop Lightsail billing.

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

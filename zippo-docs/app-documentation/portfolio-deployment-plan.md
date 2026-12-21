# ZIPPO Portfolio Deployment Plan (~$7–$10/month AWS Target)

## Goal

Deploy ZIPPO's **3-service microservice backend** (`core-api`, `mobility-api`, `worker` + `caddy` API gateway + `postgres`) as a public, interactive portfolio demo while keeping total AWS spend **under $10/month**. This plan is for synthetic demo data and occasional portfolio traffic — not real buyers, vendors, riders, or payments.

## Recommended architecture

Keep the Next.js frontend on Vercel Hobby ($0). Run the 3 backend services, PostgreSQL 17 (`pgvector` + `PostGIS`), and Caddy together on **one $7/month IPv4 Amazon Lightsail VM (1 GB RAM, 2 vCPU, 40 GB SSD) with a 2 GB swapfile**. Store uploads in a **private Amazon S3 bucket** (`ZIPPO_S3_ENABLED=true`) in the same region (`ap-southeast-1`):

- [Production Compose file](../../zippo-backend/deploy/compose.production.yml)
- [Swap setup script](../../zippo-backend/deploy/setup-lightsail-swap.sh)
- [Postgres image Dockerfile](../../zippo-backend/database/postgres/Dockerfile)
- [Caddy API gateway config](../../zippo-backend/deploy/Caddyfile)
- [S3 bucket template](../../zippo-backend/deploy/s3-bucket.yml)

```text
Visitor -> Next.js frontend on Vercel Hobby ($0)
        -> Vercel API proxy (sin1)
        -> HTTPS to the Lightsail static IPv4
        -> Caddy API Gateway on Lightsail (64 MB cap)
             ├── /internal/*      -> HTTP 403 (blocked publicly)
             ├── /health/mobility -> mobility-api:8002/health
             ├── mobility routes  -> mobility-api:8002 (180 MB cap)
             └── all other routes -> core-api:8001     (220 MB cap)
                                         │
             worker (120 MB cap) ────────┼──► internal HTTP (httpx)
                                         ▼
                                   PostgreSQL 17 (320 MB cap)
                                   schemas: core | mobility | worker | public
                                         │
                                   Private S3 bucket (uploads, usage-based)
```

| Component | Plan | Expected recurring cost |
| --- | --- | ---: |
| Frontend | Vercel Hobby (personal, non-commercial portfolio) | $0 |
| All 3 microservices, DB, Caddy | One Lightsail Linux/Unix IPv4 VM (1 GB RAM, 2 vCPU, 40 GB SSD) + 2 GB swap | **$7/month** |
| Uploaded files | Private S3 Standard bucket; 180-day expiry for demo uploads | Usage-based (~$0.01–$0.50/mo for light demo traffic) |
| Email, SMS, maps | Mock or sandbox integrations | $0 |
| Domain | Not required; connect directly to the Lightsail static IPv4 | $0 |
| **Total baseline** | | **~$7–$8/month (stays under $10/month)** |

### Memory budget on 1 GB RAM + 2 GB swap

- `postgres`: `mem_limit: 320m` (tuned: `shared_buffers=96MB`, `effective_cache_size=256MB`, `work_mem=4MB`, `maintenance_work_mem=32MB`, `max_connections=40`)
- `core-api`: `mem_limit: 220m` (`uvicorn --workers 1 --limit-concurrency 64`)
- `mobility-api`: `mem_limit: 180m` (`uvicorn --workers 1 --limit-concurrency 64`)
- `worker`: `mem_limit: 120m` (job queue + outbox relay + HTTP sweeps)
- `caddy`: `mem_limit: 64m`
- `migrate`: one-shot init container (`mem_limit: 192m`), exits before services start.

> **Why IPv4 $7/mo instead of IPv6-only $10/mo?** Standard IPv4 avoids connectivity friction with Vercel, GitHub, PyPI, and Docker Hub while keeping total cost (VM + light S3 usage) safely below $10/month. If you later outgrow 1 GB RAM, upgrade to the **$12/mo** IPv4 bundle (2 GB RAM, 60 GB SSD) without changing any application code.

## What this deployment intentionally leaves out

- ECS, RDS (starts at $15/mo), Application Load Balancer, NAT Gateway, Redis, RabbitMQ, Kafka, and SQS
- Real OTP/SMS delivery, transactional email, and paid mapping/routing APIs
- Multi-AZ failover and real personal/payment data

## Deployment steps

### 1. Confirm the cost boundary

1. Set AWS Budgets actual-cost alerts at **$5, $8, and $10** (exclude credits to track real resource burn).
2. Confirm whether AWS promotional credits apply to Lightsail and S3 in your Billing console.

### 2. Create the Lightsail VM & enable swap

1. Create a Linux/Unix **1 GB, $7/month** IPv4 bundle in Singapore (`ap-southeast-1`).
2. Attach its included static IP. No domain or DNS record is required; set `ZIPPO_API_DOMAIN` to this public IPv4. Caddy 2.10.1 or later can obtain a public Let's Encrypt IP certificate with the `shortlived` profile. These certificates last 160 hours and Caddy renews them automatically. Keep ports 80 and 443 reachable for ACME validation. [Let's Encrypt IP certificates](https://letsencrypt.org/2026/01/15/6day-and-ip-general-availability), [Caddy support for IP certificates](https://github.com/caddyserver/caddy/issues/7118)
3. Firewall rules: allow TCP `80` and `443` publicly; allow SSH only from your IP. **Do not** open `5432`, `8000`, `8001`, or `8002`.
4. After installing Docker Engine + Compose plugin and cloning the repo, run:

   ```bash
   cd zippo-backend
   sudo ./deploy/setup-lightsail-swap.sh
   ```

### 3. Create the private S3 bucket

Deploy [s3-bucket.yml](../../zippo-backend/deploy/s3-bucket.yml) in `ap-southeast-1` with a globally unique bucket name, create a dedicated IAM user using [s3-upload-policy.example.json](../../zippo-backend/deploy/s3-upload-policy.example.json), and put the credentials in `.env.production`. Keep `ZIPPO_S3_ENABLED=true`.

### 4. Configure secrets and deploy

1. Copy [production.env.example](../../zippo-backend/deploy/production.env.example) to `zippo-backend/.env.production`.
2. Set `ZIPPO_API_DOMAIN` to the Lightsail static IPv4 and `ZIPPO_ACME_EMAIL` to an email you monitor. Generate fresh 32-byte hex secrets with `openssl rand -hex 32` for:
   - `POSTGRES_PASSWORD`
   - `CORE_DB_PASSWORD`
   - `MOBILITY_DB_PASSWORD`
   - `WORKER_DB_PASSWORD`
   - `ZIPPO_API_KEY`
   - `ZIPPO_JWT_SECRET_KEY`
   - `ZIPPO_INTERNAL_SERVICE_KEY`
3. Start the stack and verify HTTPS + internal route blocking:

   ```bash
   chmod 600 .env.production
   ./deploy/deploy-production.sh
   ./deploy/check-production.sh
   ```

   `check-production.sh` checks `https://<lightsail-static-ip>/health`, `https://<lightsail-static-ip>/health/mobility`, and confirms `https://<lightsail-static-ip>/internal/v1/config/active` returns HTTP `403`.

### 5. Seed demo data (production)

```bash
docker compose --env-file .env.production -f deploy/compose.production.yml \
  run --rm migrate python seed.py
```

### 6. Connect Vercel

Set `ZIPPO_BACKEND_URL=https://<lightsail-static-ip>` and `ZIPPO_API_KEY=<matching key>` in Vercel (server-side only, never `NEXT_PUBLIC_`).

## Local Docker Compose & Auto-Seeding

The updated [docker-compose.yml](../../zippo-backend/docker-compose.yml) runs the full 3-service architecture locally with automatic migration and **idempotent auto-seeding**:

```bash
cd zippo-backend
docker compose up --build
```

- `gateway` (Caddy) listens on `http://localhost:8000` (same single origin as before).
- `core-api` listens on `http://localhost:8001` (direct debug).
- `mobility-api` listens on `http://localhost:8002` (direct debug).
- `migrate` runs `alembic upgrade head` and `python seed.py` automatically (`ZIPPO_AUTO_SEED=true` by default; set `ZIPPO_AUTO_SEED=false` to skip seeding).
- `postgres` persists data in the `zippo_pgdata` volume with schemas `core`, `mobility`, `worker`, and `public`.

## Teardown checklist

Stopping a Lightsail instance **does not** stop billing. When finished with the demo, delete the Lightsail instance, any unused static IPs/snapshots, and empty/delete the S3 bucket stack if no longer needed.

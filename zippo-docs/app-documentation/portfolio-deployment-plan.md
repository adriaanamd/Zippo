# ZIPPO Portfolio Deployment Plan

## Goal

Deploy ZIPPO as a public, interactive portfolio demo while keeping recurring costs low. This plan is for synthetic demo data and occasional portfolio traffic. It is not a production deployment for real buyers, vendors, riders, or payments.

## Recommended architecture

Keep the Next.js frontend on Vercel and run the FastAPI backend, Postgres-backed worker, and PostgreSQL database together on one Amazon Lightsail VM. The repository already has a Docker Compose stack for these services, and its PostgreSQL image combines pgvector with PostGIS:

- [Backend Compose file](../../zippo-backend/docker-compose.yml)
- [Postgres image Dockerfile](../../zippo-backend/postgres/Dockerfile)

```text
Visitor -> Next.js frontend on Vercel Hobby
        -> Vercel API proxy (Singapore region)
        -> HTTPS to api.<existing-domain>
        -> Caddy on Lightsail
             -> FastAPI ----+
             -> Worker -----+-> PostgreSQL
```

| Component | Plan | Expected recurring cost |
| --- | --- | ---: |
| Frontend | Vercel Hobby for a personal, non-commercial portfolio | $0 |
| API, worker, database | One Lightsail Linux/Unix VM with 2 GB RAM, 2 vCPU, and 60 GB SSD | $12/month |
| Images and uploads | Use seeded/sample images; no S3 for the initial demo | $0 |
| Email, SMS, maps | Mock or sandbox integrations | $0 |
| Domain | Use an existing domain if available | $0 extra |

The $12 Lightsail bundle is the smallest option I recommend for running the API, worker, and database together. The $7 bundle has 1 GB of memory shared by all three. At $12/month, $100 in credits would cover roughly eight months if Lightsail is eligible under the specific credit terms, before any extra charges or taxes. Confirm service eligibility and expiry in the AWS Billing console before deployment. [Lightsail pricing](https://aws.amazon.com/lightsail/pricing/), [Vercel Hobby plan](https://vercel.com/docs/plans/hobby), [AWS promotional credit terms](https://aws.amazon.com/awscredits/)

## What this deployment intentionally leaves out

- ECS, RDS, an Application Load Balancer, NAT Gateway, Redis, and SQS
- S3 uploads for the initial showcase
- Real OTP/SMS delivery, transactional email, and paid mapping/routing APIs
- Multi-AZ failover, production backups, and uptime commitments
- Real customer, vendor, rider, address, order, or payment data

The single-VM design is inexpensive and easy to understand, but it has no high availability. If the VM fails, the backend demo will be offline until it is restored. Demo data should be disposable and reseedable.

## Deployment steps

### 1. Confirm the cost boundary

1. Confirm that the $100 credit is active, its expiry date, and whether Lightsail charges are eligible.
2. Create an AWS cost budget for the deployment window. Set actual-cost alerts at absolute amounts of **$5, $10, and $12**. Add later alerts at **$75 and $90** to warn before using most of the credit.
3. Exclude credits from the budget calculation if the aim is to see the AWS resource cost before credits offset it.
4. Treat alerts as warnings, not a stop mechanism. AWS Budgets can report costs with a delay, and ordinary cost alerts do not shut down the Lightsail VM. [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html)
5. If AWS Settings offers a project Spend Limit, review it as an optional additional guardrail. Availability varies; the documented minimum is at least $20, and spend limits exclude credits. [AWS Spend Limits](https://docs.aws.amazon.com/accounts/latest/reference/create-spend-limit.html)

### 2. Create the Lightsail VM

1. Select the Linux/Unix **2 GB, $12/month** bundle in Singapore (`ap-southeast-1`).
2. Attach its included static IP.
3. Configure the Lightsail firewall to allow HTTP and HTTPS. Allow SSH only from your own IP address. Do not open PostgreSQL port `5432` or FastAPI port `8000` to the internet.
4. Use an existing domain and create an `api` subdomain pointing to the static IP. If there is no domain, keep domain registration as a separate cost; AWS credits may not cover Route 53 domain registration. [AWS promotional credit terms](https://aws.amazon.com/awscredits/)

### 3. Prepare the backend for deployment

The current `docker-compose.yml` is for local development. Keep it unchanged and use the dedicated production stack at [zippo-backend/deploy/compose.production.yml](../../zippo-backend/deploy/compose.production.yml) with the [environment template](../../zippo-backend/deploy/production.env.example). The production stack:

- Sets `ZIPPO_APP_ENV=production`, `ZIPPO_COOKIE_SECURE=true`, disables debug mode, and requires API-key authentication.
- Requires fresh API and JWT secrets and rejects short or placeholder values at startup. Generate them with `openssl rand -hex 32`.
- Keeps PostgreSQL and FastAPI ports private to the Docker network; only Caddy publishes ports `80` and `443`.
- Uses Caddy to acquire HTTPS certificates for the API subdomain, health-check FastAPI, and flush streaming responses promptly.
- Persists PostgreSQL data, uploads, and Caddy certificates in named volumes.
- Runs database migrations before the API becomes healthy, then starts one API process and one worker process.
- Rotates container logs to bound disk usage.

Use `python -m zippo.seed` for synthetic demo data and demo accounts. For a showcase, prefer sample images and mocked or sandbox integrations over real uploads, SMS, email, or mapping services. The production steps and scripts are in the [backend deployment guide](../../zippo-backend/README.md#portfolio-demo-deployment).

### 4. Connect Vercel to the API

Set these Vercel production environment variables:

- `ZIPPO_BACKEND_URL=https://api.<your-domain>`
- `ZIPPO_API_KEY=<the same strong key configured on the backend>`

The frontend already proxies requests through `/api/zippo`, which injects the API key server-side. Keep that proxy so the key is not exposed to browser code. The committed `zippo-frontend/vercel.json` sets the Vercel Function region to Singapore (`sin1`); confirm this setting after connecting the project. [Vercel function regions](https://vercel.com/docs/functions/configuring-functions/region)

### 5. Verify the portfolio demo

Before sharing the link, verify:

- The backend health endpoint responds over HTTPS.
- The Vercel app can authenticate through the API proxy.
- Core demo flows work with seeded data.
- The worker processes its Postgres-backed jobs.
- PostGIS and pgvector extensions are available after migrations.
- The tracking and rider event routes currently emit one SSE snapshot and close. If either becomes a long-lived stream, revisit the Vercel Function duration and streaming limits before deployment. [Vercel Function limits](https://vercel.com/docs/functions/limitations)
- Ports `5432` and `8000` are not reachable from the public internet.
- No real personal data or live payment/SMS credentials are present.

The [HTTPS check script](../../zippo-backend/deploy/check-production.sh) checks the public `/health` endpoint after startup.

## Keep-online and shutdown policy

- Review AWS cost data a few days after launch and at least weekly while it is online.
- Keep the demo online only while it is useful for applications, interviews, or portfolio review.
- When finished, export or discard any demo data, then **delete** the Lightsail instance. Stopping a Lightsail instance does not stop its charges; detached static IPs, snapshots, and disks can also continue to incur charges. Delete unused leftover resources too. [Lightsail billing FAQ](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-frequently-asked-questions-faq-billing-and-account-management.html), [Delete Lightsail instances](https://docs.aws.amazon.com/lightsail/latest/userguide/delete-an-amazon-lightsail-instance.html)
- If keeping the app for a portfolio link, budget $12/month after credits are exhausted, plus any domain or optional storage costs.

## Cost target

**Target recurring AWS cost: about $12/month while the backend is online.** Keep the deployment to one Lightsail VM, use Vercel Hobby for the personal portfolio frontend, and avoid additional AWS services unless a specific portfolio demo needs them.

## Repository readiness and remaining manual work

The repository now contains the production Compose stack, Caddy configuration, secret template, production startup safeguards, repeatable rollout and HTTPS check scripts, Vercel region setting, and operator instructions. A GitHub Actions workflow validates the production Compose configuration when deployment files change.

AWS and Vercel resources have not been created. Before launch, confirm the credit and budget settings, create the Lightsail instance and static IP, restrict its firewall, configure DNS, install Docker, create a private `.env.production` with new secrets, configure the Vercel project and server-side variables, seed only synthetic demo data, and follow the verification checklist above.

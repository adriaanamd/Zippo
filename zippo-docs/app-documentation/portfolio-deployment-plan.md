# ZIPPO Portfolio Deployment Plan

## Goal

Deploy ZIPPO as a public, interactive portfolio demo while keeping recurring costs low. This plan is for synthetic demo data and occasional portfolio traffic. It is not a production deployment for real buyers, vendors, riders, or payments.

## Recommended architecture

Keep the Next.js frontend on Vercel. Run FastAPI, the Postgres-backed worker, PostgreSQL, and Caddy together on one Amazon Lightsail VM. Store uploads in a private Amazon S3 bucket in the same region. The repository's PostgreSQL image combines pgvector with PostGIS:

- [Production Compose file](../../zippo-backend/deploy/compose.production.yml)
- [Postgres image Dockerfile](../../zippo-backend/postgres/Dockerfile)
- [S3 bucket template](../../zippo-backend/deploy/s3-bucket.yml)

```text
Visitor -> Next.js frontend on Vercel Hobby
        -> Vercel API proxy (Singapore region)
        -> HTTPS to api.<existing-domain>
        -> Caddy on Lightsail
             -> FastAPI ----+
             -> Worker -----+-> PostgreSQL
             -> Upload API ----> private S3 bucket
```

| Component | Plan | Expected recurring cost |
| --- | --- | ---: |
| Frontend | Vercel Hobby for a personal, non-commercial portfolio | $0 |
| API, worker, database | One Lightsail Linux/Unix VM with 2 GB RAM, 2 vCPU, and 60 GB SSD | $12/month |
| Uploaded files | Private S3 Standard bucket; 180-day expiry for demo uploads by default | Usage-based |
| Email, SMS, maps | Mock or sandbox integrations | $0 |
| Domain | Use an existing domain if available | $0 extra |

The $12 Lightsail bundle is the smallest option I recommend for running the API, worker, and database together. The $7 bundle has 1 GB of memory shared by all three. At $12/month, $100 in credits would cover roughly eight months if Lightsail is eligible under the specific credit terms, before S3 usage, extra charges, or taxes. Confirm service eligibility and expiry in the AWS Billing console before deployment. S3 has no minimum charge; storage, requests, and data transfer are usage-based. Use S3 Standard for this low-traffic demo, avoid extra storage-management features, and use the lifecycle expiry below to bound retained demo data. [Lightsail pricing](https://aws.amazon.com/lightsail/pricing/), [Amazon S3 pricing](https://aws.amazon.com/s3/pricing/), [Vercel Hobby plan](https://vercel.com/docs/plans/hobby), [AWS promotional credit terms](https://aws.amazon.com/awscredits/)

## What this deployment intentionally leaves out

- ECS, RDS, an Application Load Balancer, NAT Gateway, Redis, and SQS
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
- Persists PostgreSQL data and Caddy certificates in named volumes. When S3 is disabled, uploads fall back to the local `zippo_uploads` volume.
- Sends uploaded vendor logos/documents, product images, rider documents, and delivery proof photos to the private S3 bucket when `ZIPPO_S3_ENABLED=true`.
- Runs database migrations before the API becomes healthy, then starts one API process and one worker process.
- Rotates container logs to bound disk usage.

Use `python -m zippo.seed` for synthetic demo data and demo accounts. For a showcase, prefer sample images and mocked or sandbox integrations over real SMS, email, or mapping services. The production steps and scripts are in the [backend deployment guide](../../zippo-backend/README.md#portfolio-demo-deployment).

### 4. Create the S3 bucket

1. Deploy [s3-bucket.yml](../../zippo-backend/deploy/s3-bucket.yml) in `ap-southeast-1` with a globally unique bucket name. Keep the default private-access blocks, bucket-owner enforcement, and S3-managed encryption. The template expires objects under `zippo/` after 180 days; set `UploadExpiryDays=0` to retain them.
2. Create a dedicated IAM user for the backend and attach the least-privilege policy in [s3-upload-policy.example.json](../../zippo-backend/deploy/s3-upload-policy.example.json), replacing the bucket name. It grants only object reads and writes under `zippo/*`; do not use account-wide credentials.
3. Put the access key ID and secret in `.env.production`. These are long-term credentials for Amazon S3; keep the file mode `600` and rotate the keys if exposed. Lightsail bucket attachment credentials do not apply to an Amazon S3 bucket. [Lightsail IAM guidance](https://docs.aws.amazon.com/lightsail/latest/userguide/security_iam_service-with-iam.html), [S3 public access guidance](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html)
4. Leave `ZIPPO_S3_ENABLED=true` for S3 storage. To switch storage off while keeping existing files available, run `./deploy/migrate-s3-uploads-to-local.sh` from `zippo-backend/`, set the flag to `false`, and redeploy. New uploads then use the local volume.

### 5. Connect Vercel to the API

Set these Vercel production environment variables:

- `ZIPPO_BACKEND_URL=https://api.<your-domain>`
- `ZIPPO_API_KEY=<the same strong key configured on the backend>`

The frontend already proxies requests through `/api/zippo`, which injects the API key server-side. Keep that proxy so the key is not exposed to browser code. The committed `zippo-frontend/vercel.json` sets the Vercel Function region to Singapore (`sin1`); confirm this setting after connecting the project. [Vercel function regions](https://vercel.com/docs/functions/configuring-functions/region)

### 6. Verify the portfolio demo

Before sharing the link, verify:

- The backend health endpoint responds over HTTPS.
- The Vercel app can authenticate through the API proxy.
- Core demo flows work with seeded data.
- The worker processes its Postgres-backed jobs.
- S3 uploads and reads work, and the S3 bucket is not public.
- PostGIS and pgvector extensions are available after migrations.
- The tracking and rider event routes currently emit one SSE snapshot and close. If either becomes a long-lived stream, revisit the Vercel Function duration and streaming limits before deployment. [Vercel Function limits](https://vercel.com/docs/functions/limitations)
- Ports `5432` and `8000` are not reachable from the public internet.
- No real personal data or live payment/SMS credentials are present.

The [HTTPS check script](../../zippo-backend/deploy/check-production.sh) checks the public `/health` endpoint after startup.

### Service switches

Runtime AWS resources are limited to one Lightsail VM and one S3 bucket. IAM provides the app's restricted S3 key, CloudFormation creates/removes the bucket, and AWS Budgets sends cost alerts; none of those control-plane services run as extra app servers. DNS stays with your existing domain provider, and Caddy obtains HTTPS certificates through ACME.

| Service | Disable it | Cost behavior |
| --- | --- | --- |
| S3 upload storage | Run the migration script if existing files must remain available, set `ZIPPO_S3_ENABLED=false`, and redeploy. To remove the bucket, empty it and update `EnableS3Bucket=false`. | App stops S3 requests. Stored objects continue to incur storage charges until expired or deleted. Empty the bucket before removing it. |
| IAM app access key | After switching S3 off, deactivate or delete the app user's access key in IAM. Create a new key and update `.env.production` to re-enable S3. | IAM users and keys have no recurring compute charge; deactivation prevents the key from accessing AWS. |
| Worker container | Stop it with the production Compose file, remove `worker` from `COMPOSE_PROFILES`, and redeploy. Add the profile back to re-enable it. | Worker shares the Lightsail VM and has no separate AWS line item. |
| API, PostgreSQL, or Caddy container | Run `docker compose --env-file .env.production -f deploy/compose.production.yml stop api` (or `postgres` / `caddy`); use `start` with the same service name to re-enable it. | Lightsail keeps billing for the VM while it exists. Dependent app features will be unavailable. |
| Lightsail app stack | `docker compose ... down` stops the containers but leaves the VM running. Delete the Lightsail instance to stop its compute charges. | Export data first. Delete detached IPs and unused snapshots/disks too. |
| CloudFormation stack | After turning off S3 integration, export any data you want to keep and empty the bucket; then delete the stack or set `EnableS3Bucket=false` to remove the bucket during an update. | CloudFormation manages deployment resources; the stack is not a running server. |
| Budget alerts | Disable or delete the AWS Budget in the Billing console | Budgets are alerts; they do not stop Lightsail or S3 usage. |


Use Docker Compose `stop` and `start` with a container name to disable or re-enable API, PostgreSQL, Caddy, or the worker. Dependent app features will be unavailable while a required container is stopped, and the Lightsail VM continues to incur charges. Delete the instance to stop compute billing; recreate it from the deployment steps to bring the backend back online.

## Keep-online and shutdown policy

- Review AWS cost data a few days after launch and at least weekly while it is online.
- Keep the demo online only while it is useful for applications, interviews, or portfolio review.
- When finished, export or discard any demo data, then **delete** the Lightsail instance. Stopping a Lightsail instance does not stop its charges; detached static IPs, snapshots, and disks can also continue to incur charges. Delete unused leftover resources too. [Lightsail billing FAQ](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-frequently-asked-questions-faq-billing-and-account-management.html), [Delete Lightsail instances](https://docs.aws.amazon.com/lightsail/latest/userguide/delete-an-amazon-lightsail-instance.html)
- If keeping the app for a portfolio link, budget the Lightsail monthly charge after credits are exhausted, plus usage-based S3 storage/requests and any domain costs.

## Cost target

**Target baseline recurring AWS cost: one Lightsail VM while the backend is online, plus low-volume S3 usage.** Keep the deployment to one Lightsail VM and one S3 bucket, use Vercel Hobby for the personal portfolio frontend, and avoid adding CloudFront, RDS, ECS, or other services unless a specific portfolio need justifies them.

## Repository readiness and remaining manual work

The repository now contains the production Compose stack, Caddy configuration, private S3 bucket template and least-privilege policy, S3 storage switch, secret template, production startup safeguards, repeatable rollout and HTTPS check scripts, Vercel region setting, and operator instructions. A GitHub Actions workflow validates the production Compose configuration when deployment files change.

AWS and Vercel resources have not been created. Before launch, confirm the credit and budget settings, create the Lightsail instance and static IP, restrict its firewall, configure DNS, create the private S3 bucket and restricted IAM credentials, install Docker, create `.env.production` with fresh secrets, configure the Vercel project and server-side variables, seed only synthetic demo data, and follow the verification checklist above.

# Zippo

**Intelligent gifting. Personalized discovery. Optimized delivery.**

Zippo is an e-commerce platform focused on gift discovery, personalized product recommendations, and delivery route optimization. It brings together conventional commerce workflows and computational decision-making to simplify the process of finding, purchasing, and delivering gifts.

Originally developed as a CSP323A/L academic project, Zippo is now undergoing an independent second-generation rebuild with a stronger emphasis on maintainability, scalability, and software quality.

## Core capabilities

- **Intelligent gift finder:** Rule-based interpretation of user inputs to support gift discovery.
- **Product recommendations:** Personalized discovery designed to help customers identify relevant gifts.
- **Delivery optimization:** A customized Vehicle Routing Problem with Time Windows (VRPTW) approach to address delivery scheduling and routing constraints.
- **E-commerce experience:** Product discovery, shopping, and order workflows.

> Zippo V2 is under active development. Feature availability and interfaces may change as the rebuild progresses.

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js, React, TypeScript |
| Backend | Python, FastAPI (3 microservices + Caddy API gateway) |
| Database & storage | PostgreSQL 17 (`pgvector`, `PostGIS`), Amazon S3 |
| Automation | GitHub Actions, Docker Compose |

## Architecture

Zippo maintains separate frontend and backend applications within a single repository. The frontend handles presentation and user interaction, while the backend is split into **three independently packaged Python services** (`core-api`, `mobility-api`, and `worker`) behind a **Caddy API gateway**, backed by PostgreSQL 17 with per-service schemas and least-privilege database roles.

```mermaid
flowchart LR
    U[Customer] --> F[Next.js frontend]
    F --> G[Caddy API gateway]
    G --> C["core-api (identity, catalog, orders, cash, admin)"]
    G --> M["mobility-api (intelligence, dispatch)"]
    C <-->|"internal HTTP"| M
    W["worker (notifications, outbox relay, sweeps)"] -->|"internal HTTP"| C
    W -->|"internal HTTP"| M
    C --> D[("PostgreSQL 17 (schemas: core, mobility, worker)")]
    M --> D
    W --> D
    C --> S[(Private Amazon S3)]
```

Internal service routes (`/internal/*`) are protected by a shared service key and blocked publicly at Caddy with HTTP `403`.

## Repository structure

```text
Zippo/
├── .github/workflows/           # CI and deployment config checks
├── scripts/                     # Local development utilities
├── zippo-backend/
│   ├── packages/zippo-shared/   # Shared config, JWT auth, DTOs, HTTP clients, outbox
│   ├── services/
│   │   ├── core-api/            # identity, catalog, orders, cash, admin (:8001)
│   │   ├── mobility-api/        # intelligence M1/M2/M3, dispatch (:8002)
│   │   └── worker/              # notifications, SKIP LOCKED jobs, outbox relay
│   ├── database/                # Postgres 17 Dockerfile, Alembic, role provisioning, seed.py
│   ├── deploy/                  # Caddyfiles, Lightsail Compose stack, swap & S3 templates
│   └── tests/                   # Unit, API, E2E, invariant, and infra tests
├── zippo-docs/                  # Project documentation
├── zippo-frontend/              # Web application
└── package.json                 # Root package configuration
```

## Getting started

Clone the repository:

```bash
git clone https://github.com/adriaanamd/Zippo.git
cd Zippo
```

Start the full 3-service backend stack locally with Docker (runs migrations, provisions least-privilege database roles, seeds demo data, and exposes the Caddy gateway on `http://localhost:8000`):

```bash
cd zippo-backend
docker compose up --build
```

For frontend setup, non-Docker development, and AWS Lightsail deployment instructions, see [`zippo-backend/README.md`](zippo-backend/README.md) and [`zippo-docs/app-documentation/portfolio-deployment-plan.md`](zippo-docs/app-documentation/portfolio-deployment-plan.md).

Keep credentials and environment secrets outside version control.

## Development roadmap

- Complete the second-generation e-commerce experience.
- Refine the gift discovery and recommendation modules.
- Improve delivery optimization and validate routing constraints.
- Introduce clearer architectural boundaries as the application grows.
- Containerize the application stack and database for reproducible deployment.
- Expand automated testing, quality gates, and technical documentation.

## Original founding team

The following roles reflect the original Zippo project organization.

| Name | Initial role |
| --- | --- |
| Jennylyn Amplogio | Chief Executive Officer (CEO) |
| Mac Elroy Badar | Chief Operating Officer (COO) |
| Adriaan Dimate | Chief Technology Officer (CTO) |
| Chrysler Ivan Cacpal | Chief Financial Officer (CFO) |
| John Christian Boluntate | Chief Marketing Officer (CMO) |
| Vincent Theodore Batallones | Head of Design |

## Project history

- [Zippo V1 — Original implementation](https://github.com/adriaanamd/Zippo-old)
- [Zippo V2 — Current development repository](https://github.com/adriaanamd/Zippo)

The original version established the project's core concept. The current rebuild continues that foundation as an independent software engineering initiative.

## Acknowledgments

Zippo originated as a CSP323A/L final project. Special thanks to the original project team and our course professor for their contributions and guidance during its academic development.

**Michael John S. Rivera, MBAn**  
Course Professor, CSP323A/L  
Head of Planning Unit, DOST-III MIS

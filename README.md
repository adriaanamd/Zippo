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
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| Automation | GitHub Actions |

## Architecture

Zippo maintains separate frontend and backend applications within a single repository. The frontend handles presentation and user interaction, while the backend manages application logic, recommendation functionality, delivery optimization, and persistence.

```mermaid
flowchart LR
    U[Customer] --> F[Next.js frontend]
    F --> B[FastAPI backend]
    B --> G[Gift discovery]
    B --> R[Recommendations]
    B --> V[Delivery optimization]
    B --> D[(PostgreSQL)]
```

The diagram represents the logical architecture, not independently deployed microservices.

## Repository structure

```text
Zippo/
├── .github/workflows/   # Workflow automation
├── scripts/             # Development utilities
├── zippo-backend/       # Backend application and algorithms
├── zippo-docs/          # Project documentation
├── zippo-frontend/      # Web application
└── package.json         # Root package configuration
```

## Getting started

Clone the repository:

```bash
git clone https://github.com/adriaanamd/Zippo.git
cd Zippo
```

Install the frontend and backend dependencies using their respective project manifests. Configure the required environment variables, provision a PostgreSQL database, and follow the application-specific startup and database initialization instructions.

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

# Investing Platform

## Overview
The Investing platform will help individuals research companies, construct diversified portfolios, and track performance against market benchmarks. The product is currently in the planning phase and this repository only contains documentation. The sections below outline the initial scope, technical decisions, and the concrete steps required to bring the first version online.

## Table of Contents
1. [Product Goals](#product-goals)
2. [System Architecture](#system-architecture)
3. [Planned Tech Stack](#planned-tech-stack)
4. [Repository Layout](#repository-layout)
5. [Prerequisites](#prerequisites)
6. [Local Setup](#local-setup)
7. [Configuration](#configuration)
8. [Quality and Testing](#quality-and-testing)
9. [Deployment Workflow](#deployment-workflow)
10. [Project Roadmap](#project-roadmap)
11. [Contributing](#contributing)
12. [Support](#support)

## Product Goals
- Aggregate market data for equities, ETFs, and cryptocurrencies from vetted third-party APIs.
- Provide configurable model portfolios, rebalancing suggestions, and risk analysis tools.
- Deliver real-time dashboards with streaming quotes, alerts, and scenario analysis.
- Offer historical backtesting and paper-trading simulators so users can validate strategies safely.

## System Architecture
The first production milestone will consist of three services talking over REST and a shared event bus:

1. **Market Data Service** (FastAPI) – normalizes quotes, corporate actions, and fundamentals into PostgreSQL.
2. **Portfolio Service** (FastAPI) – tracks holdings, calculates risk metrics, and exposes rebalance endpoints.
3. **Web Client** (React + Vite) – surfaces dashboards, alerts, and modeling tools to end users.

Supporting components:
- PostgreSQL for durable storage of user portfolios and historical data.
- Redis for caching high-frequency quotes and throttling.
- Kafka (or Redpanda) as the event backbone for streaming updates to the UI.
- S3-compatible object storage for reports and exports.

Security and compliance considerations:
- All services authenticate via JWT issued by Auth0 (or a self-hosted alternative) with role-based access control.
- Transport security enforced through HTTPS/TLS everywhere.
- Audit logging persisted to a separate append-only bucket for regulatory review.

## Planned Tech Stack
| Layer | Technology | Notes |
|-------|------------|-------|
| Backend services | Python 3.11, FastAPI, SQLAlchemy | Async stack, dependency-injected services |
| Frontend | TypeScript, React 18, Vite, Tailwind CSS | Component-driven dashboards |
| Data | PostgreSQL 15, Redis 7, Kafka/Redpanda | Managed via Docker Compose locally |
| Infrastructure | Terraform, Kubernetes, GitHub Actions | GitOps-style deployments |
| Observability | Prometheus, Grafana, OpenTelemetry | Automatic trace/export pipeline |

## Repository Layout
Planned structure once implementation begins:

```
Investing/
├─ docs/                # Architecture diagrams, decision records, product specs
├─ infrastructure/      # Terraform modules, Helm charts, deployment manifests
├─ services/
│  ├─ market-data/      # Data ingestion and normalization APIs
│  ├─ portfolios/       # Portfolio management APIs
│  └─ analytics/        # Risk metrics and backtesting jobs
├─ frontend/            # Web client source, assets, and component library
├─ scripts/             # Helper utilities for seeding data and maintenance
└─ tests/               # Unit, integration, contract, and E2E suites
```

## Prerequisites
Install the following tools before cloning the repo locally:
- Git 2.40+
- Python 3.11+
- Node.js 20+ and pnpm 8+
- Docker 24+ and Docker Compose
- Make
- Terraform 1.6+

## Local Setup
1. **Clone the repository**
   ```bash
   git clone https://github.com/<org>/Investing.git
   cd Investing
   ```
2. **Create virtual environment**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   ```
3. **Bootstrap tooling** (after the initial `pyproject.toml` and `package.json` are added)
   ```bash
   make install
   ```
4. **Start local stack** (will be available once Docker Compose files are committed)
   ```bash
   make up
   # or docker compose up --build
   ```
5. **Run database migrations** (Alembic scripts to be added in `/services/market-data/migrations` and `/services/portfolios/migrations`)
   ```bash
   make migrate
   ```
6. **Seed development data**
   ```bash
   make seed
   ```

## Configuration
Create a `.env.local` file (ignored by Git) using the template below. These variables will be consumed by `docker compose`, backend services, and the web client.

```
# Market data providers
FINANCE_API_KEY=
FINANCE_API_SECRET=
FINANCE_API_BASE_URL=https://api.polygon.io

# Databases
DATABASE_URL=postgresql+psycopg://investing:investing@localhost:5432/investing
REDIS_URL=redis://localhost:6379/0

# Messaging
KAFKA_BROKERS=localhost:29092

# Authentication
AUTH_DOMAIN=investing.us.auth0.com
AUTH_AUDIENCE=https://api.investing.local
AUTH_CLIENT_ID=
AUTH_CLIENT_SECRET=
AUTH_JWT_SIGNING_KEY=
```

Additional configuration notes:
- Never commit populated `.env*` files or secrets to Git.
- Production secrets are stored in the cloud secret manager (AWS Secrets Manager or GCP Secret Manager, depending on hosting decision).
- Feature flags will be served from LaunchDarkly; the SDK keys belong in the environment configuration.

## Quality and Testing
The following checks will be enforced locally and in CI:
- `make lint` – runs Ruff (Python), ESLint (frontend), and Terraform fmt/validate.
- `make typecheck` – executes MyPy for backend services and TypeScript type checks for the frontend.
- `make test` – executes unit and integration suites with Dockerized dependencies.
- `make e2e` – runs Playwright browser tests against a locally started stack.
- `make security` – executes dependency vulnerability scans (pip-audit, npm audit, and Trivy for container images).

CI failures block merges to `main`. Developers should run the full suite before opening a pull request.

## Deployment Workflow
1. Pull requests merge into `main` only after successful reviews and green checks.
2. GitHub Actions builds service images, runs tests, and pushes tagged artifacts to GHCR.
3. A promotion workflow applies Terraform against the target environment (staging → production) and updates Kubernetes manifests via Helm.
4. ArgoCD monitors the repository and performs rolling updates with health checks.
5. Smoke tests verify API health and UI availability before the release is marked successful.

Rollback strategy:
- Helm releases retain the previous revision for immediate rollback.
- Database migrations use a forward-only strategy with pre-deployment backups.
- Feature flags gate risky functionality for progressive exposure.

## Project Roadmap
| Phase | Deliverables | Target |
|-------|--------------|--------|
| Phase 0 | Finalize architecture diagrams, pick vendors, prepare IaC scaffolding | Week 0–2 |
| Phase 1 | Implement market data service MVP with scheduled ingest and REST endpoints | Week 3–6 |
| Phase 2 | Add portfolio service, risk calculations, and authentication integration | Week 7–10 |
| Phase 3 | Ship React dashboard with live data feeds and alerting | Week 11–14 |
| Phase 4 | Harden infrastructure, add observability, and prepare SOC2-aligned controls | Week 15–18 |

Progress is tracked via GitHub Projects; update task statuses daily during stand-up.

## Contributing
1. Open an issue describing the change or bug fix you propose.
2. Create a branch from `main` following the naming convention `type/short-description` (e.g., `feat/portfolio-rebalancing`).
3. Write comprehensive tests alongside your code.
4. Run `make lint typecheck test` before pushing.
5. Submit a PR referencing the issue and request a review from at least one maintainer.
6. Address feedback promptly and ensure the branch remains up to date with `main`.

We follow the [Contributor Covenant](https://www.contributor-covenant.org/) code of conduct.

## Support
Questions, partnership inquiries, and security disclosures can be sent to [team@investing.app](mailto:team@investing.app). Please include "Investing Platform" in the subject line for faster routing.

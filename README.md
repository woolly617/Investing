# Investing Platform

## Overview
The Investing platform is intended to help users research companies, build diversified portfolios, and track performance against market benchmarks. The application will eventually provide:

- Data ingestion from financial APIs for equities, ETFs, and cryptocurrencies.
- Portfolio construction tools with configurable risk profiles and allocation strategies.
- Real-time dashboards with price updates and key metrics such as volatility, Sharpe ratio, and dividend yield.
- Backtesting and simulation capabilities for evaluating strategies before committing real funds.

## Repository Structure
At the moment this repository only contains documentation; the application code has not yet been added. As development progresses, the repository will be organized as follows:

```
Investing/
├─ docs/                # Architecture diagrams, decision records, and product specs
├─ infrastructure/      # IaC templates (Terraform, Pulumi) and deployment scripts
├─ services/            # Back-end microservices (Python/FastAPI) for data, portfolio, and analytics domains
├─ frontend/            # React-based web client for dashboards and trade simulation
├─ scripts/             # Utility scripts for data loading, quality checks, and maintenance tasks
└─ tests/               # Unit, integration, and end-to-end test suites
```

## Getting Started
Although the codebase is not yet available, you can prepare your environment to contribute once the initial services land.

1. **Install prerequisites**
   - Python 3.11+
   - Node.js 20+
   - Docker and Docker Compose
   - Make
2. **Set up a virtual environment**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   ```
3. **Install tooling** (to be executed once `pyproject.toml` and `package.json` are committed)
   ```bash
   make install
   ```

## Development Workflow
- Branch from `main` for each feature or bug fix and create pull requests with descriptive summaries.
- Follow conventional commit messages (e.g., `feat: add portfolio optimizer service`).
- Ensure all linting, unit tests, and type checks pass before submitting a PR.
- Request peer reviews and incorporate feedback before merging.

## Configuration
Environment variables will be managed through a `.env` file and can include:

| Variable | Description |
|----------|-------------|
| `FINANCE_API_KEY` | API key for market data provider (e.g., Polygon, Alpha Vantage). |
| `DATABASE_URL` | Connection string for the primary PostgreSQL database. |
| `REDIS_URL` | Redis cache endpoint for rate limiting and caching quote data. |
| `AUTH_SECRET` | Secret key for JWT token signing. |

Secrets should never be committed to version control. For local development, use a `.env.local` file ignored by Git.

## Testing Strategy
Once the code is present, the following test layers will be enforced:

- **Unit tests** for domain logic using `pytest`.
- **Integration tests** to verify API contracts and data ingestion pipelines using Dockerized dependencies.
- **End-to-end tests** powered by Playwright to validate user flows in the web client.
- **Static analysis** using `ruff`, `mypy`, and `eslint` to maintain quality.

Developers should run `make test` before pushing changes; the CI pipeline will run the same suite.

## Deployment
The production deployment will be orchestrated via GitHub Actions and Terraform:

1. Automated build and test pipelines run on every push to `main`.
2. Successful builds publish container images to a registry (e.g., GHCR or ECR).
3. Terraform applies infrastructure changes to the target cloud environment.
4. Rolling updates deploy the latest services to the Kubernetes cluster.

## Roadmap
- [ ] Scaffold FastAPI services for market data, portfolios, and analytics.
- [ ] Add PostgreSQL schema migrations with Alembic.
- [ ] Integrate third-party market data provider.
- [ ] Build React dashboard with charting and alerting.
- [ ] Implement comprehensive monitoring (Prometheus, Grafana) and alerting.

## Contributing
1. Open an issue describing the feature or bug fix you plan to tackle.
2. Fork the repository or branch from `main` with a descriptive name.
3. Submit a pull request referencing the relevant issue.
4. Follow the code of conduct and be respectful of the community.

## License
The project will be released under the MIT License. Licensing files will be added alongside the first code commit.

## Contact
For questions or to join the project, reach out to the maintainers at `team@investing.app`.

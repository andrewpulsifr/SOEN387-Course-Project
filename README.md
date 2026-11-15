# Shared Paper Portfolio

**Company:** ClearFolio. **Product:** Shared Paper Portfolio, a decision workspace where a group manages a shared paper portfolio of fictional securities. Members draft long-only BUY or SELL proposals and compare current and proposed holdings through a risk scenario; approvers commit a proposal against the portfolio version they reviewed.

SOEN 387 Phase 2 milestone service. The OpenAPI file `contracts/clearfolio-openapi.yaml` is the source of truth for every operation, schema and error code.

## Stack

- Python 3.13, Flask, served by gunicorn (debug off)
- PostgreSQL 17
- Docker Compose (two services: `db` and `api`)
- pytest with `jsonschema` contract validation

Code is layered: routes (HTTP only) → services (domain logic) → data layer (SQL). A route module never imports the database layer.

## Milestone features

- Six group operations under `/groups/{g}`: draft a proposal, read the portfolio, read a proposal, request a scenario (202 with a status URL, first poll READY), read a scenario, commit a proposal
- Signed HS256 bearer tokens; group membership and approver role come from the database
- Commit protected under concurrency: portfolio row lock, expected-version check, durable `Idempotency-Key` outcomes
- Historical mean return and sample volatility from versioned fixtures, for current and proposed holdings
- One JSON error shape `{"code", "message"}` from a locked catalog, never a stack trace
- `GET /health/live` (process) and `GET /health/ready` (database and migrations)
- One JSON log line per request with a request id, echoed in the `X-Request-ID` header; tokens are never logged
- Swagger UI as the test front end

## Deferred to Week 12

- Async worker and transactional outbox (scenarios are computed synchronously for now)
- Separately deployed mock price provider
- Custom client (Swagger UI is used instead)
- QUEUED, RUNNING and FAILED scenario states are in the contract but only READY is produced
- Stability measure (rate limit, timeout and retry, circuit breaker or cache)

## Run the service

Requires Docker with Compose.

```sh
cp -n .env.example .env          # dev-only values; never overwrites an existing .env
docker compose down -v           # optional: start from a clean database
docker compose up -d --build
curl -i http://127.0.0.1:8000/health/live
```

The API listens on `127.0.0.1:${API_PORT}` (8000 by default, never 5000, which macOS AirPlay holds). PostgreSQL is published on `127.0.0.1:${DB_PORT}` (5432). The API container starts only after the database healthcheck (`pg_isready`) passes. Database data lives in the named volume `clearfolio-postgres` and survives restarts; `docker compose down -v` deletes it.

The token secret, issuer, audience and database URL come from the environment (`.env`). Compose refuses to start if any of them is missing. The values in `.env.example` are for local development only.

Stop with `docker compose down`.

## Run the tests

```sh
python3 -m pip install -r requirements.txt
python3 -m pytest
```

Tests need no `.env` and no running containers: `tests/conftest.py` sets test-only environment values. Tests that prove a definition-of-done item carry a marker `dod1` to `dod10`, so one item can be run alone, for example `python3 -m pytest -m dod8`. Markers are strict: an unregistered marker is an error.

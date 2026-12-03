# ClearFolio milestone brief

The course outline's milestone row reads: "A running service over its published contract: the domain and data layers, the contended resource protected under concurrency, and authentication working. Short progress demo." The requirement extraction is in `docs/requirements.md`; the accepted design is in `docs/accepted-design.md`. <!-- Source register: _internal/course/sources.md -->

## Deferred to Week 12

- async worker, outbox and separately deployed mock price provider (the custom client is no longer deferred: a small same-origin workspace in `frontend/` is added alongside Swagger UI, see the README)
- QUEUED, RUNNING and FAILED scenario states, provider failure and retry: they exist in the contract but only READY is demonstrated
- stability measure (rate limit, timeout/retry, circuit breaker or cache; ch. 12)
- the backward-compatible optional metric unit field (not due at the milestone)

## What is shown

ClearFolio is a Shared Paper Portfolio Decision Workspace. Members draft long-only paper trades, compare current and proposed holdings through a scenario, and approvers commit against the analyzed portfolio version. All six proposal operations remain under `/groups/{g}`. Locally bundled Swagger UI remains the testing front end; the ClearFolio workspace at `/` is a plain HTML/CSS/JavaScript client of the same operations, started with the isolated demo launcher.

The service uses Flask, PostgreSQL and Docker Compose. Routes translate HTTP, services orchestrate protocol-free outcomes and current group authorization, pure domain/risk functions enforce rules and perform calculations, and a PostgreSQL adapter implements the repository seam. Signed HS256 bearer tokens identify users; database membership and role authorize their access. Secrets come from the environment.

Scenarios are computed synchronously from versioned fixtures. Creation still returns 202 with a status URL, and the first poll is READY. Sixty aligned daily returns supply historical mean and sample volatility for current and proposed holdings. Whole shares and exact cents determine trade effects; final fixture-date prices value and execute them. Diversification is shown through weights and volatility comparison, with no separate score or fitted financial model.

A portfolio row lock serializes commits, and an expected-version check rejects approval based on an obsolete scenario. Stale requests recover through a new scenario and explicit approval using a new key. Group-scoped idempotency records save the exact request's business outcome atomically, including failures, and retain it for the database lifetime. Replay requires current authorization.

Ledger transactions have independent IDs and a group-consistent proposal foreign key with `UNIQUE(proposal_id)` for the milestone. The portfolio lock, post-lock state check and database uniqueness enforce one transaction per proposal. A future migration will remove this uniqueness constraint when multiple transactions per proposal are supported.

## Evidence required before the walkthrough

All ten definition-of-done checks remain required: the three protected races; deterministic unprotected oversell; replay and key-reuse behavior; authentication and group isolation; live HTTP schema conformance; independently derived mean and volatility; two ordered migrations and restart durability; debug-off JSON errors; the route-import architecture test; and a clean Compose start.

Two groups each have a member, two approvers and an outsider identity without group membership. Group 1 starts with one A, CAD100 and version 0, matching the risk oracle; group 2 starts with CAD100 and no shares. Both migrations finish before an atomic first-start seed and serving traffic. Restarts preserve state. Liveness checks the process; readiness checks database access and the current migration.

HTTP request events carry the request id echoed in the response header. Successful health probes use DEBUG. Failed probes and other requests use INFO. Tokens are never logged. The demo uses the published contract and static local assets. The race cases run in a test-only harness on a disposable database, never the demo database. Each accepted race starts with CAD100, no shares and version 0; concurrent BUYs of eight C at CAD10 finish with one ledger transaction, CAD20 cash, eight C and version 1. The exact three cases and unsafe control are in `docs/concurrency-evidence.md`. ADRs explain the consequential choices; `GLOSSARY.md` defines the language, and `docs/risk-fixture-oracle.md` contains the independent calculation.

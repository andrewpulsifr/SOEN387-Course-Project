# Accepted design

Spec-ready statement of the design decisions behind the milestone service. The stack and milestone scope were fixed before these decisions and are not reopened here: Flask, PostgreSQL and Docker Compose, with the six contract operations. The owner's follow-up answers are folded into the sections below. <!-- Journal: _internal/docs/project-journal.md, cited as D-nnnn in comments. Locked scope: _internal/docs/stage-plan.md section 3. Owner answers B1-B9 = D-0023 to D-0027. -->

## 1. Module layout and layering check <!-- D-0007 -->

Package `clearfolio`:

| Module | Role |
| --- | --- |
| `app` | Composition root: builds Flask app, wires services and repository |
| `routes` | HTTP only: parse, call a service, translate the outcome to status and body. Never imports the database layer |
| `services` | Orchestration, current group authorization, transaction boundary. Return protocol-free outcomes (no HTTP types) |
| `domain`, `risk` | Pure functions and rules: trade effects, feasibility, weights, returns, mean, volatility |
| `repository` | Seam (interface) the services depend on |
| `postgres` | PostgreSQL adapter implementing the seam; the only module importing the database driver |
| `auth` | Token verification and minting helper |
| `validation` | JSON-schema request validation |

Layering test: a pytest test parses every module under `routes` with `ast`, walks `Import` and `ImportFrom` nodes (including aliases, `import x as y`, and relative imports resolved against the package), and fails if any resolves to `postgres`, the database driver or `psycopg*`. A test also proves the check detects a planted violation.

## 2. Error envelope and catalog <!-- D-0015 -->

One JSON shape for every error: `{"code": "...", "message": "..."}`. `currentVersion` is added only on version conflicts (`STALE_PORTFOLIO`). Never a stack trace; debug is off.

| Status | Codes |
| --- | --- |
| 400 | `INVALID_REQUEST` |
| 401 | `UNAUTHORIZED` |
| 403 | `FORBIDDEN` |
| 404 | `NOT_FOUND` |
| 409 | `PROPOSAL_ALREADY_COMMITTED`, `STALE_PORTFOLIO`, `SCENARIO_MISMATCH`, `SCENARIO_NOT_READY`, `STALE_SCENARIO`, `INSUFFICIENT_CASH`, `INSUFFICIENT_SHARES`, `IDEMPOTENCY_KEY_REUSED` |
| 422 | `INVALID_TRADE` |
| 500 | `INTERNAL_ERROR` |
| 503 | `NOT_READY`, `SERVICE_UNAVAILABLE` |

Boundaries from the owner's answers:

- **400 vs 422.** 400 `INVALID_REQUEST` when the body fails the JSON schema: unparseable, missing field, wrong type, quantity below 1. 422 `INVALID_TRADE` when schema-valid but not a tradable request, such as an unknown `securityId`. <!-- B6, D-0027 -->
- **Idempotency-Key header.** Missing or malformed on commit returns 400 `INVALID_REQUEST`; nothing is stored. <!-- B5, D-0027 -->
- **Unknown subject.** A valid token whose `sub` is not in `users` gets 404 `NOT_FOUND` on group resources, the same as any outsider. The token itself is valid, so this is not 401. <!-- B8, D-0027 -->
- **Scenario creation.** An infeasible trade returns 409 `INSUFFICIENT_CASH` or `INSUFFICIENT_SHARES`; a committed proposal returns 409 `PROPOSAL_ALREADY_COMMITTED`. <!-- B7, D-0027 -->

### Commit check precedence <!-- D-0015 -->

1. Authenticate (401), then authorize against current database Write membership and authorship (404 outsider or unknown subject, 403 non-author Apply or self-review). ADR-0012 supersedes separate approver permission; ADR-0007 requires independent approval before author Apply.
2. Validate request and `Idempotency-Key` (400, 422).
3. Claim the key, or replay a stored outcome for the same group, method, path and raw body; the same key with a different request returns 409 `IDEMPOTENCY_KEY_REUSED`.
4. Lock the portfolio row (`SELECT ... FOR UPDATE`).
5. Lock/reload the proposal; if resolved, 409 `PROPOSAL_ALREADY_COMMITTED`. Reject
   unknown authors, then check expected proposal revision (ADR-0013). Edited
   proposals require an explicit revision. Outstanding requests block across
   revisions; approval must be independent and for the current revision.
6. Check `expectedVersion` against the portfolio version; mismatch is 409 `STALE_PORTFOLIO` with `currentVersion`.
7. Scenario checks: linked to this proposal and revision (`SCENARIO_MISMATCH`), READY (`SCENARIO_NOT_READY`), analyzed at the current version (`STALE_SCENARIO`).
8. Cash or shares (`INSUFFICIENT_CASH`, `INSUFFICIENT_SHARES`), then atomic writes.

Authorized business failures are stored with the key (ADR-0005). A fresh key placeholder is rolled back for excluded failures (400, 401, 403, 404, 5xx). Committed-before-stale ordering is what separates the race cases: the two-proposal loser sees `STALE_PORTFOLIO`; the two-key loser sees `PROPOSAL_ALREADY_COMMITTED`.

## 3. Scenario lifecycle (ADR-0006) <!-- D-0016 -->

- Proposal retains immutable revision terms and its original draft version (ADR-0013). Authors may edit DRAFT terms through revision-checked commands at the same ID. Drafts reserve no cash or shares.
- A proposal may have several READY scenarios; each preserves its inputs and results. A same-proposal, current-revision READY scenario at the current Portfolio version may qualify for commit. The latest-summary read is deterministic; historical scenarios stay readable.
- `POST .../scenarios` returns 202 with body `{"scenarioId": ..., "statusUrl": ...}` and a `Location` header equal to `statusUrl`. The final-phase worker now advances QUEUED through RUNNING to READY or FAILED (ADR-0009 supersedes ADR-0002's synchronous milestone implementation).
- Admission snapshots Portfolio cash, version and holdings under the Portfolio-then-proposal locks, together with immutable revision identity and terms. Calculation runs in the worker after admission commits.
- Infeasible trade returns 409; a committed proposal rejects new analysis (see B7 above).
- A stale author requests a fresh scenario and commits with a new key after independent review. No automatic acceptance.
- **Status enum.** The contract keeps the full scenario status enum (QUEUED, RUNNING, READY, FAILED) so Week 12 changes no schema. This follows from the locked 202 decision. The milestone only ever produces READY.
- **Zero-value portfolio.** Weights divide by total value, which cannot be zero at scenario time: fixture prices are positive and the feasibility check runs before calculation, so an empty portfolio always gets 409 first. A test asserts that ordering. <!-- B9, D-0027 -->

## 4. Migrations, startup order and seed <!-- D-0017, D-0022 supersedes D-0018 -->

- **Migration 1:** `users(subject)`, groups, member and approver memberships, portfolios, holdings, proposals, ledger transactions. Constraints: nonnegative cash and holdings, positive quantities, group-consistent relationships, unique memberships and holdings, `UNIQUE(proposal_id)` on ledger transactions.
- **Migration 2:** scenarios, durable idempotency outcomes with `UNIQUE(group_id, idempotency_key)`, scenario foreign keys.
- `UNIQUE(proposal_id)` stays for the milestone alongside independent transaction IDs. A future migration removes it when multiple transactions per proposal are supported. An earlier non-unique variant is superseded. <!-- D-0022; superseded variant: D-0018 -->
- **Startup order:** apply both migrations under the migration protocol, then run the atomic first-start seed, then serve. Restart preserves state. Unexpected partial initialization fails clearly instead of reseeding. Seed is never destructive.
- **Migration 6:** convert all existing drafting memberships to shared Write without changing subjects, memberships or authorship (ADR-0012). Legacy role spellings remain equivalent Write aliases for deployment compatibility.
- **Migration 7:** backfill immutable revision 1, associate existing scenarios/reviews without rewriting their saved data, and retain each subsequent verdict in history (ADR-0013). Drain older application instances before enabling edits. Approval survives Portfolio-only refresh, while any edit requires analysis and approval for the new revision; outstanding requests cross edits until cleared by their reviewer.
- **Seed identities:** eight stable subjects. Per group: three Writers and one outsider; outsiders have no membership. Names containing member/approver do not confer different permissions.
- **Seed state.** Group 1: one A and CAD100, version 0, matching `docs/risk-fixture-oracle.md` so the demo scenario reproduces the oracle. Group 2: CAD100, no shares. <!-- B1, D-0023 -->

## 5. Fixtures and arithmetic <!-- D-0012, D-0019 -->

- Versioned JSON fixtures with explicit dates and decimal-string CAD prices. 61 aligned prices per security give 60 simple returns.
- Whole shares only, positive quantities. Money is integer cents in the ledger.
- Valuation and execution use the final aligned fixture date.
- Mean divides by 60; variance and covariance divide by 59 (proposal section 9).
- Portfolio risk is computed as the sample standard deviation of 60 fixed-weight portfolio returns, algebraically equal to the square root of w-prime Sigma w. No CAPM, no score.
- Expected values come from `docs/risk-fixture-oracle.md` (exact rationals, independent of production code); absolute tolerance 1e-12.
- Fixture securities: A, B (oracle) and C at constant CAD10 (concurrency cases).

## 6. Health endpoints <!-- D-0013 -->

- `GET /health/live`: process liveness, 200.
- `GET /health/ready`: database access plus both migrations completed; 200, otherwise 503 `NOT_READY`. Database checks go through services.

## 7. Locking and retry (ADR-0003) <!-- D-0008, B4 -->

Commit runs in an explicit READ COMMITTED transaction with the portfolio row lock and the expected-version check, writing state and idempotency outcome atomically. Retry the whole transaction at most three times, **only on deadlock (SQLSTATE 40P01)**. Serialization failures cannot occur under READ COMMITTED, so they are not retried. <!-- B4, D-0026 -->

## 8. Race and unsafe evidence harness <!-- D-0011, D-0020, B2 -->

One test-only harness starts the real HTTP service against a disposable database inside the Compose PostgreSQL instance and re-creates fresh state (CAD100, no shares, version 0) per case. It runs both the unsafe control and the three protected cases. The demo database is never touched. Details: `docs/concurrency-evidence.md`. <!-- B2, D-0024 -->

## 9. Logging <!-- B3, D-0025, D-0205 -->

The API and price provider classify one JSON event per HTTP request. Successful (2xx) requests on matched health routes use DEBUG and appear when either stack runs with `CLEARFOLIO_LOG_LEVEL=DEBUG`. Failed probes and other requests use INFO, the default level. Each event carries the request id echoed in `X-Request-ID`. Tokens and secrets are never logged.

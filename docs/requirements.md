# Requirements

Extracted 2026-11-14 from the four milestone PDFs: the current course project outline, the Phase 2 milestone booking page, and the Shared Paper Portfolio proposal and pitch (the proposal wins where they differ). <!-- Source register: _internal/course/sources.md --> Quotes are short; everything else is paraphrase. Section numbers refer to the current outline, `SOEN387_CourseProject_2026 (4).pdf`.

## 1. The milestone

- Row (outline section 5): "A running service over its published contract: the domain and data layers, the contended resource protected under concurrency, and authentication working. Short progress demo." Week 9, listed as Nov 12, weight 5%.
- The Proposal and Milestone "are graded on their own briefs" (section 7). **No instructor milestone brief has been found.** If one appears, compare it with this file before going further.
- Booking page: "the functions and features to be evaluated during this milestone, as specified in the project outline."

## 2. Booking page: demo rules

- Slot: Monday 2026-11-16, 4:20-4:35 PM, Saebyeok Chu, Room 1162.00, ER Building. The page says to check the discussion forum for room changes. Zoom ID is listed for online sessions.
- 15 minutes at most: up to 5 minutes for a brief presentation, the rest demo and Q&A. Slides are not required, but the team must explain the project and show it works.
- Have ready: source code for review; the features to be evaluated.
- All team members must be present. The online-session rule says to email the instructor at least one day ahead or be marked absent. The slot is in person; the owner should confirm whether that rule applies.

## 3. Common service skeleton (outline section 2)

Each property names its chapter. **Bold** marks what the milestone covers.

1. **Explicit published contract**: OpenAPI/JSON Schema a client can program against (ch. 2-3).
2. **Layered design**: interface, domain, data-source separate; rules not in handlers (ch. 5-6).
3. **Contended resource**: no overselling, no lost updates (ch. 7).
4. **Authentication and authorization**: signed tokens, no access to another user's data (ch. 8).
5. Foreign-service integration: async, retry-safe, compensation (ch. 9). **Deferred.**
6. **Idempotent, evolvable operations**: idempotency keys, documented error model, at least one backward-compatible change during the term (ch. 3).
7. **Durable persistence**: real database with migrations (ch. 6-7).
8. Deployable, observable artifact: env config, container, health checks, structured logs with correlation id (ch. 10-11). **Covered at minimal scope**: health checks and one JSON log line per request with a request id; no job ids. <!-- D-0013, D-0025 -->
9. Basic stability measure: rate limit, timeout/retry, circuit breaker or cache (ch. 12). Deferred.

## 4. Technical requirements (outline section 4)

Functional:

- Contract: valid OpenAPI 3.x with JSON Schema for request and response shapes; a **conformance check** against the running service.
- Layers: separate modules; no business rule inside a request handler.
- Concurrency: optimistic version checks or pessimistic row locks; "a short test or script that reproduces the race and shows it is prevented."
- Auth: token-based; protected operations; per-user authorization checks **in the service layer, not only at the door**.
- Async integration: foreign call off the critical path (queue, outbox or worker), retry-safe, defined failure action. Deferred.
- Persistence: real database, **at least two ordered migrations**, no data lost across a restart.
- Front end: not important, but "provide a front end for testing purpose."

Non-functional:

- No secrets in source; keys, database URLs and tokens come from the environment.
- No debug mode in the "production" run configuration; a documented, reproducible way to run (container image or one command).
- Health checks (liveness, readiness) and structured logs with a correlation id.
- Correct error, never a crash, on invalid, missing or malicious input; never a stack trace to a caller.
- Readable code organised into modules that match the layers.

## 5. Process and deliverables (outline sections 5-6)

- Commit to Git throughout; the history is evaluated. Contract first, then implementation, read and judge it, reproduce the failure, harden, integrate.
- Checkpoints: Proposal (wk 3, 5%), **Milestone (wk 9, 5%)**, code freeze plus report (wk 12, Dec 3), demo and defense (wk 12, Dec 1-3, 10%). Total 20%.
- Repo must hold: README (company, product, founders, stack, features, run instructions), the OpenAPI file, a sensible `.gitignore`, a meaningful commit history. Tag named `final` at freeze. Add instructor and TA as collaborators at the freeze.
- Report (about 5-7 pages) and final demo are out of scope for this milestone.

## 6. Final rubric (outline section 7; for orientation only)

Contract and interface 15%, layering and domain 15%, **concurrency 20%**, security 15%, foreign integration 15%, deployment and observability 10%, oral defense and report 10%. The oral defense gates the project mark: the instructor points at code and the founder explains it and makes a small change live (add a response field, tighten an authorization check, change an isolation level, make a handler idempotent). Code the founder cannot explain earns no credit. AI use is allowed; the founder is responsible for every line.

## 7. The proposal's six operations

Company ClearFolio, product "Shared Paper Portfolio Decision Workspace". Five resources: groups, portfolios, proposals, transactions, proposal-linked scenarios. All paths are under `/groups/{g}`.

| # | Operation | Success | Notes |
| --- | --- | --- | --- |
| 1 | `POST /groups/{g}/proposals` | 201 | Draft long-only BUY or SELL. Records securityId, side, quantity, current portfolio version. Reserves no cash. |
| 2 | `GET /groups/{g}/portfolio` | 200 | Cash (CAD), holdings, version. |
| 3 | `GET /groups/{g}/proposals/{p}` | 200 | Proposal and scenario state. |
| 4 | `POST /groups/{g}/proposals/{p}/scenarios` | **202** + status URL | Queues analysis. Status QUEUED, RUNNING, READY or FAILED. |
| 5 | `GET /groups/{g}/scenarios/{s}` | 200 | Status and results: current and proposed holdings, weights, mean, volatility, diversification, risk over the 60-return window. Records proposal id, portfolio version, valuation date, date range, fixture and calculation versions, observation count, units. |
| 6 | `POST /groups/{g}/proposals/{p}/commit` | 201 | Headers `Authorization: Bearer`, `Idempotency-Key`. Body `{"scenarioId","expectedVersion"}`. Response `{transactionId, proposalId, portfolioVersion, cashCad, holdings[]}`. Approvers only. |

Error model: one JSON shape, `{"code":"STALE_PORTFOLIO","message":"Refresh the portfolio and scenario","currentVersion":8}`. The proposal shows only that one code value.

Status codes:

| Code | Meaning in the proposal |
| --- | --- |
| 400 | Malformed request |
| 401 | Missing or invalid token |
| 403 | A visible group member lacks the approver role |
| 404 | Missing or hidden group, proposal or scenario (cross-group access) |
| 409 | Stale version; scenario not READY or based on another version; insufficient cash or shares; proposal already resolved; same idempotency key with a different request |
| 422 | Invalid trade |

Idempotency: same key and same request return the saved result; same key with a different request returns 409. A unique `(group_id, idempotency_key)` constraint records retries.

Concurrency: commit locks the portfolio row with `SELECT ... FOR UPDATE`, then checks role, proposal state, linked READY scenario and expected version, cash or shares and idempotency key; writes one transaction, updates balances, marks the proposal committed, bumps the version. Stale loser gets 409 with the current version. Worked example: $100 cash, two approvers each commit an $80 BUY.

Auth: signed, expiring bearer tokens; issuer, audience and group role checked; membership checked against the group in the URL for nested resources; 401, 403, 404 as above.

Finance: total value is cash plus shares x synthetic price. Weights are holding value over total. Cash has zero return and variance. 61 aligned prices give 60 simple returns, `r_t = P_t/P_(t-1) - 1`. Sample mean divides by 60; variance and covariance divide by 59; portfolio mean `w'mu`, variance `w'Sigma w`, volatility its square root. Fixed valuation-date weights apply to the same 60 returns for current and proposed views. Fictional securities, fixed fixtures, CAD, long-only, no costs. Results are historical observations, not forecasts.

Backward-compatible change promised: an optional metric unit field in version 1.

Persistence in the proposal: migration 1 (groups, memberships, portfolios, holdings, proposals, ledger transactions, rules against negative balances and duplicates); migration 2 (scenarios, outbox jobs, durable idempotency records). Health: `/health/live` and `/health/ready`; readiness only after migrations. Logs carry request and job ids, never tokens or personal data.

Proposal's week 9 promise (the pitch repeats it): API and client with group access, persistent ledger, proposal-linked async analysis, mock provider; two simultaneous BUYs against limited cash give one success and one 409; replaying a key returns the stored transaction. The instructor question in both documents: is a finite cash/share ledger with a row lock and version check meaningful enough for chapter 7?

## 8. Deferral list

Said in the first sentence of the demo. Deferred to Week 12:

- async worker
- outbox
- separately deployed mock price provider
- custom client (Swagger UI serves as the test front end); later superseded: a minimal same-origin workspace in `frontend/` is now built alongside Swagger UI
- stability measure (ch. 12)
- the backward-compatible optional metric unit field (not due at the milestone)
- QUEUED, RUNNING and FAILED scenario states, provider failure and retry: in the contract, not demonstrated

Consequences for the contract: `POST .../scenarios` still returns 202 with a status URL, and the scenario is READY on the first poll. Provider failure, retry with backoff and the FAILED state are not demonstrated. The proposal also defers live market data and competing proposals.

## 9. Differences between the proposal and the locked plan

These differences were fixed in the milestone plan before design began; the design records them and does not reopen them. <!-- _internal/docs/stage-plan.md section 3 -->

| Proposal says | Locked plan |
| --- | --- |
| FastAPI | Flask (needs an ADR) |
| Compose starts API, database, mock provider, worker | API and database only |
| Scenario computed by a worker from a mock provider | Computed synchronously from fixture prices in the repo |
| Migration 2 adds scenarios, outbox jobs, idempotency records | Outbox moves to Week 12 (see `docs/accepted-design.md` section 4) <!-- D-0017 --> |
| `/health/live`, `/health/ready` | In the milestone <!-- D-0013 --> |
| Structured logs with request and job ids | Minimal: one JSON line per request with a request id echoed in a response header; no job ids; tokens never logged |
| Web client | Swagger UI served from the OpenAPI file |

# Requirements

Sections 1-9 were extracted 2026-11-14 from the four milestone PDFs: the course project outline of that date, the Phase 2 milestone booking page, and the Shared Paper Portfolio proposal and pitch (the proposal wins where they differ). Section 10 was added 2026-11-26 for the final phase. It is taken from the current course project outline (Moodle 4721261, `SOEN387_CourseProject_2026.pdf`) and from pages 2-5 of the proposal. <!-- Source register: _internal/course/sources.md --> Quotes are short; everything else is paraphrase. Section numbers in sections 1-9 refer to the earlier outline, `SOEN387_CourseProject_2026 (4).pdf`, which the current outline supersedes. Section numbers in section 10 refer to the current outline.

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
8. Deployable, observable artifact: env config, container, health checks, structured logs with correlation id (ch. 10-11). **Milestone scope**: health checks and request ids on JSON request events. The final service logs successful health probes at DEBUG and other requests at INFO. <!-- D-0013, D-0025, D-0205 -->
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
| Structured logs with request and job ids | Request events carry the id echoed in the response header. Successful health probes are visible at DEBUG. Failed probes and other requests use INFO. Tokens are never logged. |
| Web client | Swagger UI served from the OpenAPI file |

## 10. Final requirements register

Added 2026-11-26. The register lists what the final phase must satisfy, taken from the current outline (Moodle 4721261; section numbers below) and from pages 2-5 of the proposal (Week 3, 9 and 12 promises). Each row has a stable ID, `CP-nn`, which is never renumbered. Sections 1-9 above stay as the record of the milestone. <!-- Plan C3; the proposal wins where it differs from the outline; journal ids and source paths: _internal/course/sources.md -->

How to read it:

- **Status** is `met`, `partial` or `remaining`. The baseline assessment was 2026-11-26; startup and demo evidence was reviewed on 2026-12-03. Unverified rows retain their baseline status rather than implying completion of the final submission or defense.
- **Proof** names the definition-of-done check ("DoD n", the ten checks that `python3 scripts/check_dod.py` runs), an accepted design record (ADR) or a test. Named tests are evidence pointers, not a claim that every test was rerun in this documentation pass. A remaining row can identify a verification gap. <!-- Definition of done: _internal/docs/stage-plan.md section 4 -->
- **Rubric** is the outline's section 7 criterion and weight for the final demo and defense. Rows that no criterion names say "none listed". The outline gives the Milestone as 10% in its checkpoint table and in section 7, yet its total line reads Proposal 5% + Milestone 5% + Demo & defense 10% = 20%. This register uses only the section 7 weights, which total 100%. <!-- Weight conflict logged for the owner: _internal/course/sources.md -->

| ID | Requirement | Source | Rubric criterion and weight | Status | Proof, or "remaining" |
| --- | --- | --- | --- | --- | --- |
| CP-01 | A valid OpenAPI 3.x description with JSON Schema for request and response shapes, and a conformance check of the running service against it. Extend it for the new scenario states and fields. | outline §2, §4 | Contract & interface design 15% | met | DoD 5; `tests/run_conformance.py`; `contracts/clearfolio-openapi.yaml`. Extension for QUEUED, RUNNING, FAILED and new fields: remaining |
| CP-02 | Interface, domain/service and data-source layers in separate modules, with no business rule in a request handler. The design should survive swapping the interface style. The worker and the provider adapter must keep the separation. | outline §2, §4, §7 | Layering & domain design 15% | met | DoD 9. Worker and adapter: remaining |
| CP-03 | The contended resource stays correct under simultaneous requests (no overselling, no lost updates). A short script reproduces the race and shows it is prevented. The choice of optimistic or pessimistic control is justified. | outline §2, §4, §7 | Concurrency correctness 20% | met | DoD 1 and 2; ADR 0003; `docs/concurrency-evidence.md` |
| CP-04 | Token-based authentication on protected operations. Per-user authorization enforced in the service layer, not only at the door. One concrete attack defended and demonstrated. | outline §2, §4, §7 | Security (authn/authz) 15% | met | DoD 4; ADR 0004; `docs/control-inventory.md`. Naming the attack in the report and showing it in the demo: CP-22f, CP-23 |
| CP-05 | At least one operation calls a service the company does not own: here a mock price provider that runs separately from the API. | outline §2; proposal p3 | Foreign integration & failure handling 15% | remaining | remaining |
| CP-06 | The foreign call runs outside the request's critical path, through a queue, an outbox table or a background worker. | outline §2, §4, §7 | Foreign integration & failure handling 15% | remaining | remaining |
| CP-07 | The foreign call is safe to retry, using an idempotency key. | outline §2, §4, §7 | Foreign integration & failure handling 15% | remaining | remaining |
| CP-08 | A defined action when the foreign call ultimately fails: compensation or a human step. | outline §2, §4, §6.2, §7 | Foreign integration & failure handling 15% | remaining | remaining |
| CP-09 | State-changing operations that a client may retry accept idempotency keys. | outline §2 | Contract & interface design 15% | partial | Commit only (DoD 3). The other two POST operations take no key; whether they need one is a grill decision |
| CP-10 | A documented error model. | outline §2, §7 | Contract & interface design 15% | met | The contract's one error shape and code list; DoD 5 and 8 |
| CP-11 | At least one backward-compatible change to the service's own contract during the term, shown in the contract and demonstrated. | outline §2, §6.2, §7; proposal p2 | Contract & interface design 15% | partial | The optional `history` field of a READY scenario is already an additive change inside the same contract version. A deliberate, documented change shown to a client: remaining (see CP-32) |
| CP-12 | A real database with at least two ordered migrations and no data lost across a restart. | outline §2, §4 | none listed | met | DoD 7; `scripts/run_restart.py`. The proposal's migration for outbox jobs: remaining (CP-25) |
| CP-13 | Configuration, keys, database URLs and tokens come from the environment; no secrets in source. | outline §2, §4, §6.1 | Deployment, observability & stability 10% | met | `tests/test_compose.py`; `.env.example` holds placeholders only; `.gitignore` excludes `.env` |
| CP-14 | A container image or equivalent, or a single documented command, to run the service; no debug mode in the production run configuration. The Compose file must also start the provider and the worker. | outline §2, §4, §7 | Deployment, observability & stability 10% | met | Extracted `0bf4ae4` archive: README clean four-service startup and `python3 scripts/check_dod.py` passed all ten checks on 2026-12-03, including DoD 8 (debug/errors) and 10 (Compose). Disposable project only; package-boundary checks passed. <!-- tests/test_submission_package.py --> |
| CP-15 | Liveness and readiness health checks. | outline §2, §4, §7 | Deployment, observability & stability 10% | partial | `/health/live` and `/health/ready` for the API. Worker and provider: remaining |
| CP-16 | Structured logs that carry a correlation identifier through a request. | outline §2, §4, §7 | Deployment, observability & stability 10% | partial | JSON request events with a request id at INFO, with successful matched health probes at DEBUG (`service_logging.py`). See CP-31 for worker correlation. |
| CP-17 | At least one stability measure working: rate limiting, a timeout with retry-and-backoff, a circuit breaker on the foreign call, or a cache. | outline §2, §7 | Deployment, observability & stability 10% | remaining | remaining |
| CP-18 | A correct error, never a crash and never a stack trace, on invalid, missing or malicious input. Extend this to the worker and provider paths. | outline §4 | none listed | met | DoD 8; `tests/test_hostile_input.py`. Worker and provider paths: remaining |
| CP-19 | Clear, readable code organised into modules that match the layers. | outline §4 | none listed | met | DoD 9; module layout of `clearfolio/` |
| CP-20 | A front end for testing. | outline §4 | none listed | met | The workspace in `frontend/` and Swagger UI; the browser tests |
| CP-21 | GitHub repository with the instructor and TA added as collaborators (or public) and its URL on Moodle. It holds a README (company and product name, founders, stack, feature list, setup and run instructions), the OpenAPI file, a sensible `.gitignore`, no secrets or generated folders, and a meaningful commit history. A tag or release named `final` at code freeze. | outline §6.1 | none listed (the tag is what is graded) | partial | README, contract, `.gitignore` and the history exist. The README names no founders yet; the owner chose "Andrew Pulsifer" as the founder name (solo founder). The `final` tag, the collaborators and the Moodle URL: remaining |
| CP-22 | A PDF report of about five to seven pages with the parts in CP-22a to CP-22i. The outline's pairs-only contribution statement does not apply to a solo founder. | outline §6.2, §7 | Oral defense & report 10% | remaining | remaining |
| CP-22a | Overview: the company, the product, its intended clients (which programs call it and why) and the main operations. | outline §6.2 | Oral defense & report 10% | remaining | remaining |
| CP-22b | Contract and interface: the operations, request and response shapes, the error model and one backward-compatible change. | outline §6.2 | Oral defense & report 10% | remaining | remaining |
| CP-22c | Architecture: how the three layers fit together and where the foreign integration sits, with a simple diagram. | outline §6.2 | Oral defense & report 10% | remaining | remaining |
| CP-22d | Data model and concurrency: schema and migrations, the contended resource, the race it invites and how it is prevented (optimistic or pessimistic, and why). | outline §6.2 | Oral defense & report 10% | remaining | remaining |
| CP-22e | Foreign integration and failure handling: the outside service, how the call stays off the critical path, how it is made safe to retry, and what happens when it ultimately fails. | outline §6.2 | Oral defense & report 10% | remaining | remaining |
| CP-22f | Security self-review: where untrusted input and callers enter, and how authentication, per-user authorization and input validation work. Name one attack defended against. | outline §6.2 | Oral defense & report 10% | remaining | remaining |
| CP-22g | AI collaboration log: three to five examples, each with the prompt, what the assistant produced, and what was changed and why. Show where the assistant was wrong, incomplete or insecure. | outline §6.2, §7 | Oral defense & report 10% | remaining | remaining |
| CP-22h | Limitations and future work. | outline §6.2 | Oral defense & report 10% | remaining | remaining |
| CP-22i | Instructions to run the service. | outline §6.2 | Oral defense & report 10% | remaining | README startup and `docs/workspace-demo.md` supply run instructions; `scripts/check_dod.py` is the clean-start check. Inclusion in the final PDF report remains unverified. |
| CP-23 | A demo of about 10 to 12 minutes with: the main workflow end to end, including the foreign integration succeeding; one failure handled gracefully; one security measure working; the concurrency script showing no overselling; two or three slides on the product, architecture and hardest problem; and an individual oral defense in which the code is explained and a small change is made live. The defense gates the project mark. | outline §6.3, §7 | Oral defense & report 10% (the defense gates the whole project mark) | remaining | `docs/workspace-demo.md` documents the workflow; `tests/run_races.py` and DoD 1/4 cover race and authorization witnesses. A timed human presentation and instructor-chosen live code change are not established by automated checks. |
| CP-24 | Treat every AI suggestion as a hypothesis to verify against course material and specifications, and keep the AI collaboration log. | outline §6.2, §8 | Oral defense & report 10% | partial | The journal records AI corrections since the milestone. The log as report content: CP-22g |
| CP-25 | A scenario request saves the job and the outbox event in one database transaction, then returns 202 with a status URL. | proposal p3 | Foreign integration & failure handling 15% | remaining | remaining |
| CP-26 | A worker calls the mock provider outside the request path. Status moves QUEUED, RUNNING, then READY or FAILED. A unique job result prevents duplicate writes, and queued or interrupted work is recovered after a restart. | proposal p3 | Foreign integration & failure handling 15% | remaining | remaining |
| CP-27 | The worker fails the job when dates are missing or misaligned, instead of mixing price windows. | proposal p3 | Foreign integration & failure handling 15% | remaining | remaining |
| CP-28 | The worker retries timeouts and temporary 5xx responses with bounded exponential backoff. After the last retry the scenario is FAILED and tells the member to request a new one. | proposal p3 | Foreign integration & failure handling 15% | remaining | remaining |
| CP-29 | A failed analysis never changes the ledger. Failed jobs stay visible. Portfolio reads and new scenario requests continue while the worker retries. | proposal pp3-4 | Foreign integration & failure handling 15% | remaining | Verification pointers: `tests/test_analysis_worker.py`, `tests/test_consumer_compatibility.py`, `scripts/run_worker_recovery.py`. A fresh combined failure/visibility/continued-admission check was not run in this startup rehearsal; retain status pending that evidence. |
| CP-30 | Docker Compose starts the API, the database, the mock provider and the worker. | proposal p4 | Deployment, observability & stability 10% | met | Extracted `0bf4ae4` archive: `docker compose up -d --build --wait` made all four services healthy; `python3 scripts/check_dod.py` passed DoD 10 and all nine other checks on 2026-12-03. `compose.yaml` retains exactly db, api, price-provider and worker. |
| CP-31 | Logs carry request ids and job ids, and never tokens or personal information. | proposal p4 | Deployment, observability & stability 10% | partial | Request id and no tokens in logs today. Job ids: remaining |
| CP-32 | An optional metric unit field is added to version 1 without changing any existing response field. | proposal p2 | Contract & interface design 15% | remaining | remaining |
| CP-33 | Week 12 demo: a proposal moves from QUEUED to READY, current and proposed risk are compared, an approver commits, a stale simultaneous commit is rejected, and recovery from a provider failure is shown. | proposal p5 | Oral defense & report 10%, with the criteria it exercises | remaining | DoD 1 and `tests/run_races.py` cover stale rejection. `docs/workspace-demo.md` distinguishes clean and seeded baselines. ADR-0012 supersedes approver-Apply with independent Writer approval then author Apply. A human runner-led browser/failure presentation remains to be recorded; terminal auto mode cannot establish it. |
| CP-34 | Week 12 code freeze: results are validated against documented expected outputs, and tests cover missing or misaligned dates and cross-group access. | proposal p5 | Foreign integration & failure handling 15%; Security 15% | partial | Oracle in `docs/risk-fixture-oracle.md` (DoD 6); cross-group 404 (DoD 4). Missing or misaligned dates as a worker failure: remaining (CP-27) |
| CP-35 | Week 12 code freeze: document the fixture method, units, assumptions and limits. | proposal p5 | Oral defense & report 10% | partial | `docs/risk-fixture-oracle.md` and the contract descriptions cover the milestone fixtures. The final documentation: remaining |

### Coverage of the outline and the proposal

Every bullet below maps to at least one ID above. The proposal's Week 12 code-freeze list also names migrations, Compose instructions, OpenAPI docs, health checks, bounded retries and the AI error log; they map to CP-12 and CP-25, CP-14 and CP-30, CP-01, CP-15, CP-28, and CP-22g and CP-24.

| Outline bullet | IDs |
| --- | --- |
| §2 explicit published contract | CP-01 |
| §2 layered design | CP-02 |
| §2 contended resource | CP-03 |
| §2 authentication and authorization | CP-04 |
| §2 integration with a foreign service | CP-05, CP-06, CP-07, CP-08 |
| §2 idempotent, evolvable operations | CP-09, CP-10, CP-11 |
| §2 durable persistence | CP-12 |
| §2 deployable, observable artifact | CP-13, CP-14, CP-15, CP-16 |
| §2 basic stability measure | CP-17 |
| §4 contract, layers, concurrency, auth | CP-01, CP-02, CP-03, CP-04 |
| §4 async integration | CP-06, CP-07, CP-08 |
| §4 persistence | CP-12 |
| §4 front end | CP-20 |
| §4 no secrets; no debug mode and a reproducible run | CP-13, CP-14 |
| §4 health checks and correlation-id logs | CP-15, CP-16 |
| §4 correct error on bad input | CP-18 |
| §4 readable modules matching the layers | CP-19 |
| §6.1 repository contents, `final` tag, collaborators, Moodle URL | CP-21 |
| §6.2 report parts | CP-22, CP-22a to CP-22i |
| §6.3 live demo, concurrency demonstration, slides, oral defense | CP-23 |
| §7 contract & interface design | CP-01, CP-10, CP-11 |
| §7 layering & domain design | CP-02 |
| §7 concurrency correctness | CP-03 |
| §7 security | CP-04 |
| §7 foreign integration & failure handling | CP-05 to CP-08, CP-23 |
| §7 deployment, observability & stability | CP-13 to CP-17 |
| §7 oral defense & report | CP-22, CP-23, CP-24 |

| Proposal Week 12 promise (p5) | IDs |
| --- | --- |
| Code freeze: migrations, Compose instructions, OpenAPI docs, health checks, bounded retries, AI error log | CP-12, CP-25, CP-14, CP-30, CP-01, CP-15, CP-28, CP-22g |
| Code freeze: results validated against documented expected outputs; missing or misaligned dates and cross-group access tested | CP-34, CP-27 |
| Code freeze: fixture method, units, assumptions and limits documented | CP-35 |
| Demo: QUEUED to READY | CP-26, CP-33 |
| Demo: current and proposed risk compared | CP-33 |
| Demo: commit with an approver | CP-33 |
| Demo: stale simultaneous commit rejected | CP-03, CP-33 |
| Demo: recovery from provider failure shown | CP-28, CP-29, CP-33 |

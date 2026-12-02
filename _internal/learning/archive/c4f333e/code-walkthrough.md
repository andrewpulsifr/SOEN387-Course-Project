# Learn the ClearFolio code

**Goal:** explain a commit from the request header to the ledger row, then identify where to change its behavior.

> **Key idea:** a member proposes a trade; a scenario describes its effect at one portfolio version; an approver commits it. The service checks permission and freshness, then stores the trade and its replay result in one transaction.

**Code snapshot:** `c4f333e`, reviewed 16 November 2026. Source links name functions as well as lines so you can find them after an edit. Browser source panels contain a build-time snapshot; rebuild after changing code.

Since the first edition (`40bad73`) three things were added. Each READY scenario stores a dated history. A plain HTML/JS workspace in `frontend/` calls the same six operations. `scripts/demo.py` launches an isolated demo stack that uses the prices-demo-v2 fixture. The commit path traced below is unchanged.

| What you need now | Read | Rough planning time |
| --- | --- | --- |
| Understand the shape | The example below, then section 4 | 5 to 10 minutes |
| Follow the decisions | Sections 1 to 3 with the code open | 20 to 35 minutes |
| Make one change | One drill in section 5 | 20 to 45 minutes |
| Test your understanding | Five questions from section 6 | 5 to 15 minutes |

These are estimates, not targets. Stop after any checkpoint. On return, use the section heading and its **Next** cue.

**Words used here:** a *proposal* stores trade terms; a *scenario* stores analysis at a version; the *portfolio* stores current cash and holdings; the *ledger* records executed trades. An *idempotency key* identifies one exact commit request. See the [project glossary](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/GLOSSARY.md).

## 1 Follow one real commit

> **Key idea:** the HTTP layer translates the request; the service owns the decision and transaction; the data layer executes SQL.

```text
Request → authentication → route → service → data layer → ledger
                                      ↘ pure trade rules
```

### Start with the state change

Group 1 starts with CAD100, one A, and version 0. Proposal 1 is BUY 1 B. Scenario 1 is READY and was analyzed at version 0. The caller is `g1-approver1`.

```http
POST /groups/1/proposals/1/commit
Authorization: Bearer <token for g1-approver1>
Idempotency-Key: demo-commit-1
Content-Type: application/json

{"scenarioId": 1, "expectedVersion": 0}
```

> **Expect:** 201, `transactionId: 1`, `portfolioVersion: 1`, `cashCad: "0.00"`, and one A plus one B. One ledger row is stored. These IDs assume a clean seed and this first trade; an existing database may have different IDs.

### Checkpoint 1 Authenticate before entering the route

`authenticated` verifies the token and puts its subject in `g.subject`. A subject answers **who**; it does not grant a group role. No database query has happened at this point.

**Open:** [`authenticated`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/auth.py#L11) → [`TokenAuth.verify`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/auth.py#L51).

<details>
<summary>Inspect token verification and request setup</summary>

The header must split into a bearer scheme and one token; the scheme comparison is case-insensitive. PyJWT verifies the signature, issuer, audience, and expiration with the accepted algorithm pinned to HS256. `sub`, `iss`, `aud`, `iat`, and `exp` are required. `InvalidToken` becomes 401.

Before routing, [`request_log.register`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/request_log.py#L40) records a start time and accepts a caller's `X-Request-ID` only if it matches `[A-Za-z0-9-]{1,64}`; otherwise it creates a UUID. Flask's integer path converters reject nonnumeric IDs before the view runs.

</details>

### Checkpoint 2 Let the route translate HTTP

The route checks the caller's current approver role **before parsing the body**. It then parses JSON, validates the body and key against the contract, and passes the values to the service.

**Open:** [`routes.proposals.commit`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/proposals.py#L27) and [`validate_commit_request`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/validation.py#L39).

Keep the raw body bytes in view: the service hashes those bytes. Two JSON bodies with different spacing are different requests for idempotency, even if they parse to the same object.

<details>
<summary>Inspect parsing and validation failures</summary>

[`request_json`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/json_body.py#L8) translates malformed or excessively nested JSON into a contract error. Runtime validation reads the request schema from [OpenAPI](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/contracts/clearfolio-openapi.yaml). An invalid body or key returns 400 before anything is stored. A member's malformed commit still returns 403 because authorization came first; [`test_commit.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_commit.py#L67) verifies that order.

</details>

### Checkpoint 3 Start one unit of work

`commit` tries the whole transaction at most three times, retrying only deadlocks. `_commit_once` opens a READ COMMITTED session and rechecks the caller's role inside that transaction.

**Open:** [`ProposalService.commit`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L110), [`_commit_once`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L121), and [`PostgresProposalRepository.session`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py#L19).

The transaction boundary is the service's `with self.repository.session()` block. A clean exit commits; an exception rolls back. The data layer supplies that transaction mechanism, while the service decides which operations belong together.

### Checkpoint 4 Claim or replay the key

Before taking the portfolio lock, the service checks integer ranges, hashes the raw body, and claims `(group, key)`. If that key already identifies this same method, path, and hash, it returns the stored outcome.

**Open:** [`_commit_once`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L121) and [`claim_key`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py#L68).

**Remember:** permission is checked again even for a replay. Another current approver in the same group may replay; a revoked approver may not.

<details>
<summary>Inspect key outcomes and rollback behavior</summary>

| Situation | Result |
| --- | --- |
| Same group, key, method, path, and bytes | Original 201 or stored business 409 body |
| Existing key with a different request | 409 `IDEMPOTENCY_KEY_REUSED`; original outcome remains |
| New authorized business success or conflict | Store 201 or 409 in the command transaction |
| Invalid range for stored scenario ID or version | 422 before the key is claimed |
| 400, 401, 403, 404, or infrastructure failure | Does not bind a new key |

A business conflict is caught, saved, and raised **after** the transaction commits. Raising it inside the block would roll back its saved outcome. Other exceptions roll back the new key claim and trade writes together. See [ADR 0005](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0005-durable-idempotency-outcomes.md) and [`test_idempotency.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_idempotency.py#L89).

</details>

### Checkpoint 5 Decide under the portfolio lock

The service locks the group's portfolio row, reloads the proposal, and checks the following in order. Order matters: it decides which conflict the client sees.

| Order | Decision | Rejection |
| --- | --- | --- |
| 1 | Proposal exists in this group | 404 |
| 2 | Proposal is not already committed | `PROPOSAL_ALREADY_COMMITTED` |
| 3 | `expectedVersion` equals the locked portfolio version | `STALE_PORTFOLIO` with `currentVersion` |
| 4 | Scenario belongs to this proposal and is READY | `SCENARIO_MISMATCH` or `SCENARIO_NOT_READY` |
| 5 | Scenario was analyzed at this portfolio version | `STALE_SCENARIO` |
| 6 | Cash or shares can fund the trade | `INSUFFICIENT_CASH` or `INSUFFICIENT_SHARES` |

All named conflicts in this table return 409.

**Open:** [`_commit_trade`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L156) and [`lock_portfolio`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py#L61).

The pure [`apply_trade`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/domain.py#L51) function computes new cash and holdings without mutating its input. Money uses integer cents and final fixture-date prices; formatting into decimal strings happens at the service boundary.

### Checkpoint 6 Store one atomic result

The transaction writes the ledger row, cash, holdings, new portfolio version, COMMITTED proposal state, and saved idempotency outcome. They commit together.

**Open:** [`record_trade`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py#L94), [`save_commit`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py#L104), and [`save_outcome`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py#L87).

<details>
<summary>Inspect database backstops and the HTTP response</summary>

The [first migration](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/migrations/001_core.sql) forbids negative cash and shares, constrains ledger amount to quantity times price, and permits one ledger transaction per proposal. The [second migration](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/migrations/002_scenarios_idempotency.sql) makes a key unique per group and requires its stored status and body to be both set or both empty.

The route returns the service's dict as JSON with 201. A `TradeConflict` is translated to its body and 409 by [`routes.errors.register`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/errors.py#L58). The response hook adds `X-Request-ID` and logs method, path, status, and duration. It excludes headers, bodies, and tokens. See [`request_log.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/request_log.py#L48).

</details>

> **Check:** the client times out after the transaction commits and sends exactly the same request. Does a second ledger row appear?

<details>
<summary>Check your explanation</summary>

No. After current authorization succeeds, the existing key returns the original stored response, including its `transactionId`. The replay does not run `_commit_trade` again.

</details>

- [ ] I can name the transaction boundary and explain the replay path.

**Next:** section 2 shows where a rejected request stops.

**Resume state:** group 1, approver, proposal 1, scenario 1, reviewed version 0.

## 2 Find where a rejected request stops

> **Key idea:** authentication asks who the caller is; authorization asks whether that caller can access this group and perform this action.

| Request | Stops at | Client sees | New key bound |
| --- | --- | --- | --- |
| Missing, forged, expired, wrong-audience token | Authentication decorator | 401 `UNAUTHORIZED` | No |
| Valid `g2-member` asks for group 1 portfolio | Membership check in service | 404 `NOT_FOUND` | No |
| Valid `g1-member` commits in group 1 | Approver check, before JSON parsing | 403 `FORBIDDEN` | No |

### Trace one example of each

**401:** `GET /groups/1/portfolio` with a forged token reaches [`TokenAuth.verify`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/auth.py#L51). PyJWT rejects the signature; [`authenticated`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/auth.py#L11) returns 401. The view and database never run. [`test_portfolio.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_portfolio.py#L78) proves this even with an invalid database URL.

**404:** the same GET as `g2-member` passes authentication. [`read_portfolio`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/portfolio.py#L10) opens a read-only REPEATABLE READ snapshot and reads group 1 membership. There is no matching membership, so it raises `NotFound`. Outsiders, unknown subjects, missing groups, and cross-group resources share this response to avoid revealing group existence.

**403:** a commit as `g1-member` passes authentication and membership. [`_authorize`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L191) sees a member rather than an approver and raises `Forbidden`. No body parsing or key claim has happened; an approver can later use that key.

<details>
<summary>Inspect the common error envelope and other statuses</summary>

[`error_response`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/errors.py#L43) builds a generic `code` and `message`; `STALE_PORTFOLIO` also carries `currentVersion`. Exception details never enter the client message.

- Invalid schema or JSON: 400 `INVALID_REQUEST`.
- A schema-valid trade reference outside the stored numeric range: 422 `INVALID_TRADE`.
- Unsupported method 405 becomes contract 404; 413 and 415 become 400.
- An unexpected exception is logged server-side and becomes 500 `INTERNAL_ERROR`.
- Debug defaults off and `PROPAGATE_EXCEPTIONS` is false in [`create_app`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/app.py#L23); the error envelope is retained even with debug enabled.

See [`FRAMEWORK_STATUS`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/errors.py#L34), [ADR 0004](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0004-token-identity-and-database-authorization.md), and [`test_auth.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_auth.py#L48).

</details>

> **Check:** a valid member sends a malformed commit body. Which status wins?

<details>
<summary>Check your prediction</summary>

403. The commit route calls `authorize_commit` before parsing the JSON. A valid caller outside this group gets 404 at that same stage.

</details>

- [ ] I can explain the difference between 401, 403, and 404 using these callers.

**Next:** section 3 separates the three commit protections.

## 3 Match each protection to its failure

> **Key idea:** the lock protects concurrent decisions; the version protects approval across time; the key protects a repeated request.

| Mechanism | Concrete failure | What prevents it |
| --- | --- | --- |
| Portfolio row lock | Two commits both spend the same CAD100 | Decide one at a time, then read the current state |
| Expected and analyzed versions | An approver accepts an obsolete analysis | Reject a version that no longer matches |
| Durable idempotency outcome | A lost response causes a retry | Replay the saved result without another trade |

### The lock serializes decisions

Without the lock, two BUY 8 C requests can both read CAD100 and each write CAD20, eight C, version 1. The ledger records CAD160 spent while displayed cash is CAD20. A non-negative balance constraint misses this because each stale write is positive.

With `FOR UPDATE`, the second commit waits until the first transaction ends. Under READ COMMITTED, subsequent reads see the winner's committed state. The proposal is reloaded **after** the lock.

**Open:** [`lock_portfolio`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py#L61), the [unsafe adapter](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/unsafe_adapter.py#L31), and the [waiting-commit test](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_commit_concurrency.py#L17).

### The version protects the review gap

No lock stays open while a person reviews a scenario. If another trade changes the portfolio between review and approval, `expectedVersion` no longer matches. The service returns `STALE_PORTFOLIO` even if there is enough cash.

The reader must request a new scenario, review it, and commit with a new key. Version checks alone would not serialize this code: two unlocked transactions could both read version 0 and pass the check.

**Open:** [`_commit_trade`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L156), [ADR 0003](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0003-portfolio-lock-and-version.md), and [ADR 0006](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0006-refresh-analysis-and-approval.md).

### The key protects the retry

Concurrent duplicates queue on the unique key insert. If the first transaction commits, the waiting request reads and replays its outcome. If the first rolls back, the waiter can claim the key and execute the command itself.

The key is claimed before the portfolio lock. A stored outcome therefore replays without being judged against a later portfolio state.

**Open:** [`claim_key`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py#L68) and [rollback handoff coverage](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_idempotency.py#L212).

### Read the race results

**Prepare:** Docker's Compose database must be running and host Python dependencies installed. The command runs on the Mac, using disposable test databases, and verifies that demo rows remain unchanged.

```sh
python3 tests/run_races.py
```

> **Expect:** the command exits successfully, and each race matches the table below.

The previous measured run took about three seconds; your machine may differ. See [concurrency evidence](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/concurrency-evidence.md) for the full proof.

| Race | Expected result |
| --- | --- |
| Unsafe control | Two 201s; CAD160 ledger spending; CAD20 displayed; ledger-implied cash −CAD60 |
| Two proposals, two keys | One 201, one 409 `STALE_PORTFOLIO` |
| One proposal, two keys | One 201, one 409 `PROPOSAL_ALREADY_COMMITTED` |
| Same request and key twice | Two identical 201s, one transaction ID, one ledger row |

Every protected case ends with CAD20, eight C, version 1, and one ledger trade. This is a different fixture setup from the walkthrough's BUY 1 B.

<details>
<summary>Inspect deadlock handling and isolation choices</summary>

SQLSTATE 40P01 is translated to `TransactionDeadlocked`; the service retries the entire unit of work, at most three total attempts. After the third failure the client gets 503 and the new key remains unbound.

The current implementation does not retry serialization failures (40001). Changing commit isolation to REPEATABLE READ can cause a waiting writer or same-key insert to abort with 40001, surfaced as 503 by this adapter. Read-only REPEATABLE READ snapshots still belong in portfolio reads and scenario input capture. See drill 3, [`session`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py#L19), and [concurrency tests](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_commit_concurrency.py#L98).

</details>

> **Check:** why does the two-proposal loser return `STALE_PORTFOLIO` rather than `INSUFFICIENT_CASH`?

<details>
<summary>Check your explanation</summary>

After the lock wait, it sees version 1. The version comparison runs before trade feasibility. For one proposal with two keys, the earlier proposal-state check finds COMMITTED first.

</details>

- [ ] I can give a different failure example for the lock, the version, and the key.

**Next:** section 4 maps the code; section 5 lets you practice one change.

## 4 Find the layer that owns a change

> **Key idea:** follow the responsibility, then open the file. Routes never import the database layer.

| Responsibility | Open | What belongs here |
| --- | --- | --- |
| Startup | [`build_app`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/wsgi.py#L17), [Dockerfile](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/Dockerfile#L18) | Migrate, seed, then create the app |
| Wiring | [`create_app`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/app.py#L23) | Environment config, price fixture selection, auth, service/repository wiring, demo credentials in demo mode, error/log hooks, six blueprints |
| HTTP | [commit route](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/proposals.py#L27) | Authentication, parsing, validation, service call, JSON/status |
| Client | [`frontend/`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/frontend/index.html), [workspace route](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/workspace.py) | Static page and script that call the six operations; never SQL, signing or permission rules ([boundary test](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_frontend_boundary.py)) |
| Use cases | [`ProposalService`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L13), [portfolio service](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/portfolio.py), [demo credentials](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/demo.py) | Group authorization, transaction scope, retries; in demo mode, one-hour tokens for the seeded subjects |
| Pure rules | [domain](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/domain.py), [risk](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/risk.py), [fixture](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/fixture.py) | Feasibility, integer cents, risk calculations and the history series (growth index, 20-return rolling volatility); no Flask or SQL |
| Storage | [proposal repository](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py), [migrations](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/migrations/001_core.sql) | SQL, constraints, connections; only this layer imports psycopg |
| Published behavior | [OpenAPI](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/contracts/clearfolio-openapi.yaml), [contract tests](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/contract.py) | Operation schemas, statuses, shared error model |

The app factory receives a repository factory. Production supplies `PostgresProposalRepository`; the race harness injects the unsafe test adapter through that seam. Deployment config cannot select it. [`test_layering.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_layering.py#L81) enforces the route/database dependency rule; [`test_races.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_races.py#L16) checks the production seam.

<details>
<summary>Inspect startup, risk, and health entry points</summary>

- [`create_app`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/app.py#L23) builds HTTP wiring without migrations or seeding. [`build_app`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/wsgi.py#L17) performs startup database work first.
- [`migrate`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/migrate.py#L21) applies recorded migrations under an advisory lock. [`seed`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/seed.py#L30) preserves existing data and refuses partial initialization.
- [`calculate_risk`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/risk.py#L30) uses 60 daily returns, a sample-variance denominator of 59, and fixed weights. From the same returns, [`growth_index`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/risk.py#L62) and [`rolling_volatility`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/risk.py#L72) build the saved history. The independent [risk oracle](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/risk-fixture-oracle.md) explains the numbers.
- [`health.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/health.py#L16) separates process liveness from readiness; [database readiness](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/health.py#L6) checks reachability and migration state.

Course anchors: Chapters 5 and 6 for layers and service-owned transactions, Chapter 2 section 2.8 for contract first, Chapter 7 for locks and versions, and Chapter 8 for identity and resource authorization. [Course references](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/_internal/course/course-references.md) records the source locations and how ClearFolio extends each pattern.

</details>

> **Check:** you add a portfolio response field. Which layers need attention?

<details>
<summary>Check your answer</summary>

Start with the contract and response test, retrieve the field in the data layer, and include it in the service result. The existing route can still serialize the result unchanged. Drill 1 makes this concrete.

</details>

- [ ] I can locate the contract, service, data query, and behavior test for a change.

**Next:** choose one drill. You do not need to complete all three in one session.

## 5 Practice one change

> **Warning:** use a clean throwaway checkout or scratch copy. Do not run these experiments over uncommitted work. They deliberately change behavior and should not be merged into the milestone.

The failure counts below come from the original stage 6 scratch runs at `40bad73`. They warn you which callers are affected; expect different counts today.

Since `40bad73`, browser tests (`tests/test_browser_*.py`) and the workspace tests also exercise portfolio reads and member analysis. Expect them among the failures.

### Drill 1 Add a response field

**Goal:** `GET /groups/{g}/portfolio` includes `groupName` from `groups.name`.

**Lesson:** a response change crosses the contract, data, and service layers.

1. In the [Portfolio schema](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/contracts/clearfolio-openapi.yaml#L458), add `groupName` to `required` and define a nonempty string property. `additionalProperties: false` means an undeclared response field fails contract validation.
2. In the [portfolio response test](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_portfolio.py#L33), expect `"groupName": "Group 1"`. Run the targeted test and observe a failure.
3. Add `group_name(conn, group_id)` in [data access](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/portfolio.py). Keep `load_portfolio`'s existing tuple shape: proposal reads and commits already unpack it.
4. In the [portfolio service](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/portfolio.py#L20), include the field within the same read-only snapshot. The route needs no change.

```sh
python3 -m pytest tests/test_portfolio.py
```

<details>
<summary>Find the other callers and proof commands</summary>

The original incomplete change failed 16 tests. Other hard-coded portfolio bodies occur in [`test_commit.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_commit.py#L48), [`test_contract.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_contract.py#L246), [`race_harness.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/race_harness.py#L143), and [`run_restart.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/scripts/run_restart.py#L184). Group 2 expects `"Group 2"`. The workspace renders the portfolio from the response, so check the browser tests that compare it with SQL.

```sh
python3 -m pytest -m dod5
python3 tests/run_conformance.py
python3 -m pytest
```

</details>

**Done when:** the field matches the correct group, contract validation passes, and the full suite is green.

### Drill 2 Make scenario requests approver only

**Goal:** members can draft and read, but requesting a scenario requires an approver.

**Lesson:** one authorization line has contract and caller consequences.

1. Add a member-gets-403 test in [`test_scenarios.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_scenarios.py), validating the error response.
2. Update the [scenario operation](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/contracts/clearfolio-openapi.yaml#L116) description and declare 403 `FORBIDDEN`. Update [`EXPECTED_ERRORS`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_contract.py#L58).
3. In [`request_scenario`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L45), use `_authorize(..., approver=True)`. `Forbidden` already has an HTTP mapping.
4. Change shared helpers and conformance calls that previously requested a scenario as a member.

<details>
<summary>Find the setup failures before chasing individual tests</summary>

At `40bad73` the one-line change broke dozens of tests with `Scenario failed: HTTP 403` during setup. Today it also breaks the workspace flows that analyze as `g1-member` (control inventory SC-*, PR-05, LA-06) and the [restart harness](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/scripts/run_restart.py#L41), which requests scenarios as `g1-member`. Start with `request_scenario` and `ready` in [`test_scenarios.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_scenarios.py#L34), `prepared` in [`test_commit.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_commit.py#L20), `prepare_case` in [`race_harness.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/race_harness.py#L31), and live calls in [`conformance.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/conformance.py#L117). Add a live 403 case: the conformance harness requires every declared operation/status pair to be exercised or explicitly exempted.

```sh
python3 -m pytest -m dod4
python3 tests/run_conformance.py
python3 -m pytest
```

</details>

**Done when:** the new authorization test and required checks pass, and members retain their intended draft/read behavior.

### Drill 3 Change the commit isolation level

**Goal:** predict and observe what changing READ COMMITTED to REPEATABLE READ does.

**Lesson:** stronger isolation can change client-visible failures when retry policy stays the same.

**Do:** change only the write-session isolation in [`db/proposals.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py#L28). Before running, predict whether the waiting commit returns 409 or 503.

```sh
python3 -m pytest tests/test_commit_concurrency.py tests/test_races.py tests/test_idempotency.py
```

<details>
<summary>Compare with the original observed result</summary>

The original scratch run had 14 failures. A waiting transaction's earlier membership query fixed its REPEATABLE READ snapshot. When `FOR UPDATE` encountered a row changed since that snapshot, PostgreSQL aborted with 40001; this adapter surfaced it as 503. Same-key races also encountered serialization failures.

The injected deadlock trigger checks for `read committed`, so those tests failed for an additional reason. The unsafe oversell control no longer reproduced the oversell because REPEATABLE READ aborted a concurrent writer. That safety outcome still fails the control's intended demonstration.

Adopting this isolation properly would require retrying 40001, re-deciding on retry to retain business conflicts, and revising [ADR 0003](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0003-portfolio-lock-and-version.md) and journal D-0026. This drill does not authorize that production change.

</details>

**Done when:** you can explain the 503, then undo the experiment in the throwaway checkout and confirm the original `dod1` behavior.

- [ ] I completed one drill and can name the affected contract, tests, and layers.

**Next:** try a few questions below without opening their answers first.

## 6 Check understanding in small sets

Pick one set. Say an answer aloud or sketch it, then open the answer and inspect its source. Revisit uncertain questions in a later session. A checkbox records practice, not mastery.

### Architecture questions 1 to 5

<details>
<summary>1 Why can routes never import the database layer</summary>

Routes translate HTTP; services own use-case policy and transactions. This keeps transport separate from storage. The AST check in [`test_layering.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_layering.py#L43) detects forbidden imports, including aliases and relative imports.

</details>

<details>
<summary>2 Where is the commit transaction boundary</summary>

The service's session block in [`_commit_once`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L121). It groups the key, domain decision, ledger, balances, proposal state, and outcome. See [ADR 0003](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0003-portfolio-lock-and-version.md), extending Chapter 6's Service Layer boundary.

</details>

<details>
<summary>3 What does build_app do that create_app does not</summary>

[`build_app`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/wsgi.py#L17) migrates and seeds before calling [`create_app`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/app.py#L23). Keeping startup database work out of the app factory lets HTTP tests construct an app without a reachable database.

</details>

<details>
<summary>4 Why validate requests from OpenAPI</summary>

[`validation.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/validation.py#L12) loads the published schema so implementation checks do not maintain a second copy. Response tests validate against that same contract. This applies Chapter 2 section 2.8's contract-first workflow.

</details>

<details>
<summary>5 Where is the seam for replacing PostgreSQL</summary>

The repository factory passed to [`create_app`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/app.py#L23) and the session API used by `ProposalService`. A new adapter must preserve those transaction and persistence semantics; changing the factory alone does not prove equivalence.

</details>

### Commit questions 6 to 10

<details>
<summary>6 Trace a commit from its header to the ledger</summary>

Authenticate → authorize before parsing → validate → service session and reauthorization → claim key → lock → reload and check → apply trade → store trade and outcome → commit → HTTP 201. Start at [`routes.proposals.commit`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/proposals.py#L27).

</details>

<details>
<summary>7 What does FOR UPDATE lock and for how long</summary>

The group's portfolio row until the transaction ends. Under this READ COMMITTED protocol, the waiting transaction then reloads current portfolio and proposal state. See [`lock_portfolio`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py#L61).

</details>

<details>
<summary>8 Why both a lock and a version</summary>

The lock serializes overlapping commits. The version rejects an approval based on analysis reviewed earlier, when no transaction lock was held. See section 3 and [ADR 0003](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0003-portfolio-lock-and-version.md).

</details>

<details>
<summary>9 Why use READ COMMITTED for commits</summary>

The service can re-read the winner's state after a lock wait and return a precise 409. A switch to REPEATABLE READ introduces 40001 aborts that this retry policy does not handle. See drill 3 and [ADR 0003](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0003-portfolio-lock-and-version.md); adopting SERIALIZABLE would also require reconsidering abort/retry behavior.

</details>

<details>
<summary>10 Why claim the key before locking the portfolio</summary>

A replay returns its stored outcome before later portfolio state is inspected. Concurrent duplicates queue on the unique key claim. Compare [`_commit_once`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L121) with [`_commit_trade`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L156).

</details>

### Replay and race questions 11 to 15

<details>
<summary>11 What happens to two simultaneous requests with the same key</summary>

The unique insert makes the second wait. It replays if the first commits, or claims and executes if the first rolls back. See [`claim_key`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/proposals.py#L68).

</details>

<details>
<summary>12 Which outcomes bind a new key</summary>

Authorized business 201 and 409 outcomes are stored with the command. Malformed requests, authentication/authorization failures, hidden resources, range-invalid references, and infrastructure failures do not bind a new key. See [`_commit_once`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L121) and [ADR 0005](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0005-durable-idempotency-outcomes.md).

</details>

<details>
<summary>13 Why does a nonnegative constraint miss the oversell</summary>

Both stale writes independently store positive CAD20. The contradiction appears when two CAD80 ledger rows are reconciled against the original CAD100. See the [unsafe adapter](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/unsafe_adapter.py) and [harness](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/race_harness.py#L168).

</details>

<details>
<summary>14 What is retried and what happens after the third deadlock</summary>

Only 40P01 deadlocks trigger a fresh whole-transaction attempt, at most three total attempts. Exhaustion returns 503, with the new key unbound. See [`commit`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L110).

</details>

<details>
<summary>15 Why do the first two protected races return different conflicts</summary>

One proposal with two keys hits COMMITTED first. Two proposals hit the changed portfolio version. Those checks occur in that order in [`_commit_trade`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L156).

</details>

### Identity questions 16 to 20

<details>
<summary>16 What does the token prove and what does it omit</summary>

It authenticates a signed subject with valid issuer, audience, and time claims. It does not grant a current group role. See [`verify`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/auth.py#L51) and [ADR 0004](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0004-token-identity-and-database-authorization.md).

</details>

<details>
<summary>17 Why read the role on every request including replay</summary>

A revoked approver must lose permission even with an unexpired token. `_commit_once` authorizes before replay. See [`_authorize`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L191) and [replay authorization coverage](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_idempotency.py#L120).

</details>

<details>
<summary>18 Why return 404 to an outsider</summary>

It keeps absent groups and inaccessible groups indistinguishable to that caller. A member lacking an action role instead gets 403. See [`_authorize`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L191), applying Chapter 8's item-access check.

</details>

<details>
<summary>19 What does pinning HS256 prevent</summary>

Verification does not accept the token's choice of an arbitrary algorithm, including `none`. See [`verify`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/auth.py#L51) and [`test_auth.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_auth.py#L29).

</details>

<details>
<summary>20 Who can mint tokens and why is there no login endpoint</summary>

Anyone holding the configured shared secret can mint. The development CLI supplies local demo identities, and no HTTP route mints a token on request. In demo mode only, `GET /demo/bootstrap` hands the workspace tokens the API minted at startup for the eight seeded subjects; it never mints for a subject named in a request. See [`services/demo.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/demo.py). See [`mint`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/auth.py#L40) and the [`main` CLI](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/auth.py#L66), [ADR 0004](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0004-token-identity-and-database-authorization.md).

</details>

### Data and domain questions 21 to 25

<details>
<summary>21 Why integer cents and where are they formatted</summary>

Trade arithmetic stays in exact integer units. [`price_to_cents`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/fixture.py#L34) converts fixture prices to cents, and [`select_fixture`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/fixture.py#L22) picks one of the two supported fixtures (prices-v1 or prices-demo-v2); [`_money`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L214) formats response strings. The portfolio-read service uses Decimal formatting.

</details>

<details>
<summary>22 Why divide returns by 60 and variance by 59</summary>

The fixture has 60 daily returns and uses sample variance with one degree of freedom removed. The history's rolling volatility applies the same rule to each window of 20 returns, so it divides by 19. See [`calculate_risk`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/risk.py#L30), [`rolling_volatility`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/risk.py#L72) and the independent [oracle](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/risk-fixture-oracle.md).

</details>

<details>
<summary>23 What is in the migrations and how are concurrent runners serialized</summary>

The [first](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/migrations/001_core.sql) defines core groups, users, portfolios, proposals, and ledger storage; the [second](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/migrations/002_scenarios_idempotency.sql) adds scenarios and idempotency outcomes. [`migrate`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/migrate.py#L21) uses an advisory lock and a migration ledger.

</details>

<details>
<summary>24 What happens after restart or partial seeding</summary>

The named volume keeps data. Startup records migrations once and preserves an already seeded database. Startup refuses a partially initialized database and leaves it as it is. See [`seed.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/seed.py#L30) and [`run_restart.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/scripts/run_restart.py).

</details>

<details>
<summary>25 Why return 202 when a scenario is already READY</summary>

The milestone keeps the proposal's 202/status-URL contract while computing synchronously. A future worker can change internals behind that interaction. See [ADR 0002](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0002-synchronous-scenario-analysis.md) and the [scenario route](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/scenarios.py#L12).

</details>

### Error and operation questions 26 to 30

<details>
<summary>26 How does an exception become a JSON error</summary>

[`routes.errors.register`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/errors.py#L58) maps domain/service errors to the catalog. The catch-all logs unexpected detail server-side and returns a generic 500 envelope. [`create_app`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/app.py#L23) disables exception propagation.

</details>

<details>
<summary>27 Why do 405 and 413 or 415 become 404 and 400</summary>

The service exposes its locked contract catalog. An unsupported method maps to NOT_FOUND; body/format failures map to INVALID_REQUEST. See [`framework_code`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/errors.py#L51), journal D-0029.

</details>

<details>
<summary>28 What belongs in a request log and what stays out</summary>

Method, path, status, duration, and request ID are logged. Headers, bodies, and tokens are excluded. See [`request_log.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/request_log.py#L1).

</details>

<details>
<summary>29 How do liveness and readiness differ</summary>

Liveness proves the process responds. Readiness checks database reachability and completed migrations. See [health routes](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/health.py#L16) and [database check](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/db/health.py#L6).

</details>

<details>
<summary>30 Where are the ten done checks and how do I run one</summary>

[`CHECKS`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/scripts/check_dod.py#L24) maps each criterion to its evidence. Run a marker such as `python3 -m pytest -m dod4` for a targeted item. Restart durability remains a separate script because it restarts containers. The complete runner resets the demo volume, so read its preparation instructions before using it.

</details>

**Stop here:** write down one question that is still uncertain and the next file to open. Return to that question in your next session.

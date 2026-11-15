# Code walkthrough

Stage 6 of `_internal/docs/stage-plan.md`. The goal is that you can explain and change any part of ClearFolio. Every claim below points at a file and line in the code as of the commit that adds this file (the code is unchanged since the stage 5 verification at 094d51c, journal D-0058, apart from the layering self-test in 4d0db37). If a line number drifts after an edit, search for the quoted name.

Read it with the code open. Sections 1 and 2 trace real requests, section 3 explains the three concurrency protections, section 4 has the three drills, and section 5 is the question list.

## 0. Map

| Layer | Files | What it does |
| --- | --- | --- |
| Process start | `Dockerfile:18`, `clearfolio/wsgi.py:17-21` | gunicorn runs `build_app()`: migrate, seed, then build the app |
| Composition root | `clearfolio/app.py:20-42` | Reads config from the environment, builds `TokenAuth` and `ProposalService`, registers the error handlers, the request log and five blueprints |
| HTTP (routes) | `clearfolio/routes/*.py` | Authenticate, parse, validate, call a service, turn the result into a status and body. Never imports `clearfolio.db` (`clearfolio/routes/__init__.py:3`, enforced by `tests/test_layering.py:81`) |
| Services | `clearfolio/services/proposals.py`, `services/portfolio.py`, `services/health.py` | Group authorization, transaction boundaries, retries. Raise protocol-free errors from `services/errors.py` |
| Pure domain | `clearfolio/domain.py`, `clearfolio/risk.py`, `clearfolio/fixture.py` | Trade feasibility and effect in integer cents, risk statistics, fixture loading. No Flask, no SQL |
| Data | `clearfolio/db/*.py`, `clearfolio/db/migrations/*.sql` | The only code that imports `psycopg`. Exposes plain tuples and two storage errors (`db/errors.py:4-9`) |
| Contract | `contracts/clearfolio-openapi.yaml` | Source of truth for paths, schemas and error codes. Request validation reads it at runtime (`clearfolio/validation.py:12-22`); tests validate responses against it (`tests/contract.py`) |

The service object is built once per app (`app.py:31-33`) with a repository factory argument. Production passes `PostgresProposalRepository` (`app.py:20`); only the race harness passes the unsafe test adapter (`tests/unsafe_adapter.py:15`), and deployment config cannot select it (`app.py:21`, `tests/test_races.py:16`).

## 1. One commit traced through every layer

The request: approver `g1-approver1` commits proposal 1 in group 1, using scenario 1 analyzed at version 0.

```
POST /groups/1/proposals/1/commit
Authorization: Bearer <token for g1-approver1>
Idempotency-Key: demo-commit-1
Content-Type: application/json

{"scenarioId": 1, "expectedVersion": 0}
```

Result: `201 {"transactionId": 1, "proposalId": 1, "portfolioVersion": 1, "cashCad": "0.00", "holdings": [...]}` (the demo's BUY 1 B; checked against a live stack with `scripts/demo_curl.sh`).

### 1.1 Before the route

1. **Request id.** `routes/request_log.py:43-46` runs before every request and stores a request id (the caller's `X-Request-ID` if it matches `[A-Za-z0-9-]{1,64}`, line 21 and 35-37, otherwise a new UUID) and a start time on `flask.g`.
2. **Routing.** Flask matches `@bp.post("/groups/<int:g_id>/proposals/<int:p_id>/commit")` at `routes/proposals.py:27`. The `<int:...>` converters mean a non-numeric id never reaches the view; Flask's 404 is turned into the contract's `NOT_FOUND` by `routes/errors.py:83-85`.
3. **Authentication.** The `@authenticated` decorator (`routes/proposals.py:28`, defined at `routes/auth.py:11-22`) splits the `Authorization` header, requires exactly `Bearer <token>` (line 14-16), and calls `TokenAuth.verify` (line 18). `verify` (`clearfolio/auth.py:49-61`) decodes with PyJWT using the shared secret, pins `algorithms=["HS256"]` (line 53), checks issuer and audience (line 54), and requires `sub`, `iss`, `aud`, `iat` and `exp` (line 55). PyJWT itself checks the signature and `exp`. The subject string is stored as `g.subject` (`routes/auth.py:18`). No database access has happened yet.

### 1.2 Route

`routes/proposals.py:29-40`:

1. **Authorize first** (line 31). `service.authorize_commit(g_id, g.subject)` opens a read-only session and checks that the subject is an approver of this group (`services/proposals.py:98-104`). This runs before the body is parsed, so a non-approver with a malformed body still gets 403 or 404, not 400 (`tests/test_commit.py:67-76`).
2. **Parse JSON** (line 32). `request_json()` (`routes/json_body.py:8-14`) wraps `request.get_json()`. Flask turns bad JSON into a 400 that the error handler maps to `INVALID_REQUEST`; deep nesting raises `RecursionError`, translated here.
3. **Validate** (line 33). `validate_commit_request` (`clearfolio/validation.py:39-46`) validates the body against the `CommitRequest` schema pulled from the contract file (line 19-22: it reads `paths[path].post.requestBody...schema` and attaches `components`), then checks the `Idempotency-Key` header with a full-string match (line 45). Either failure raises `InvalidRequest`, which becomes 400. Nothing is stored.
4. **Call the service** (line 34-39) with the two integers, the key, the method, the path and the **raw body bytes** (`request.get_data()`, line 38). The raw bytes matter for idempotency: two bodies that parse to the same JSON but differ in spacing are different requests.
5. **Translate** (line 40): the returned dict becomes JSON with status 201.

### 1.3 Service: retry loop and unit of work

`ProposalService.commit` (`services/proposals.py:106-115`) calls `_commit_once` up to three times, retrying only on `TransactionDeadlocked` (line 113-114). After three deadlocks it raises `ServiceUnavailable` (line 115), which is 503 with the key unbound (D-0030).

`_commit_once` (`services/proposals.py:117-150`) is one database transaction:

| Step | Line | What happens | Error if it fails |
| --- | --- | --- | --- |
| Open session | 120 | `repository.session()` opens a connection and runs `SET TRANSACTION ISOLATION LEVEL READ COMMITTED` as the first statement (`db/proposals.py:25-29`) | 503 if PostgreSQL is unreachable (`db/proposals.py:32-33`) |
| Reauthorize | 122 | `_authorize(..., approver=True)` again, inside this transaction, so a role revoked after line 31 of the route is still caught | 404 / 403 |
| Range check | 125-126 | `scenarioId` must fit BIGINT and `expectedVersion` INTEGER, before the key is bound | 422 `INVALID_TRADE` |
| Hash | 127 | SHA-256 of the raw body | |
| Claim key | 128 | `session.claim_key(...)` (`db/proposals.py:68-85`) | |
| Replay | 129-136 | If the key already exists: different method, path or hash is 409 `IDEMPOTENCY_KEY_REUSED` (line 131-132); a stored 409 is re-raised with its stored body (line 133-135); a stored 201 body is returned as is (line 136) | 409 |
| Business logic | 138 | `_commit_trade(...)` | 404 or a 409 `TradeConflict` |
| Store outcome | 139-145 | A `TradeConflict` is caught and **stored** with the key as a 409 (line 143); success is stored as a 201 (line 145) | |
| Commit | end of the `with` block, after 145 | Leaving the block commits the transaction (psycopg commits on a clean exit and rolls back on an exception) | |
| Raise stored conflict | 146-147 | The 409 is raised only after its outcome has committed | 409 |

Any other exception leaves the `with` block by raising, so psycopg rolls back the key claim and every write together. That is why 400, 401, 403, 404 and 5xx never bind a key (ADR-0005, `tests/test_idempotency.py:89`).

### 1.4 Service: the protected decision

`_commit_trade` (`services/proposals.py:152-184`), in the order of accepted design section 2:

1. **Lock** (line 153). `session.lock_portfolio` runs `SELECT group_id FROM portfolios WHERE group_id = %s FOR UPDATE` (`db/proposals.py:61-66`) and then re-reads cash, version and holdings (line 66, `db/portfolio.py:31-41`). A second commit for the same group waits here until the first transaction ends.
2. **Reload the proposal** (line 154-157) after the lock, so its state is current.
3. **Already committed?** (line 160-161) 409 `PROPOSAL_ALREADY_COMMITTED`.
4. **Version** (line 162-163). `expectedVersion` from the body must equal the locked version, else 409 `STALE_PORTFOLIO` with `currentVersion` (`services/errors.py:45-46`).
5. **Scenario** (line 164-170). It must belong to this proposal (`SCENARIO_MISMATCH`), be READY (`SCENARIO_NOT_READY`) and have been analyzed at this version (`STALE_SCENARIO`). The query is group-scoped (`db/proposals.py:135-139`).
6. **Domain rule** (line 171-175). `apply_trade` (`clearfolio/domain.py:51-68`) checks feasibility (`domain.py:41-48`: BUY needs cash, SELL needs shares) and returns new cash and holdings without mutating the input. Prices are the final fixture date's, in integer cents (`clearfolio/fixture.py:39-43`). Infeasible becomes 409 `INSUFFICIENT_CASH` / `INSUFFICIENT_SHARES`.
7. **Writes** (line 176-180). `record_trade` inserts one ledger row (`db/proposals.py:94-102`); `save_commit` writes cash and the new version, replaces the holdings rows and marks the proposal COMMITTED (`db/proposals.py:104-119`).
8. **Response body** (line 181-184): money formatted from cents by `_money` (line 210-211).

The database adds backstops under all of this: cash and holdings can never go negative (`db/migrations/001_core.sql:26,33`), one ledger row per proposal (`001_core.sql:62`), the ledger amount must equal quantity × price (`001_core.sql:59`), one key per group (`002_scenarios_idempotency.sql:37`), and status and body are both set or both empty (`002_scenarios_idempotency.sql:38`).

### 1.5 Back out through HTTP

The 201 dict goes back to `routes/proposals.py:40`. `routes/request_log.py:48-60` adds the `X-Request-ID` header and writes one JSON log line with method, path, status and duration (never headers, bodies or tokens, module docstring line 6-7).

A 409 instead travels as a `TradeConflict` exception. `routes/errors.py:63-65` returns its `body` with status 409. For a replayed 409 the body is the stored one (`services/errors.py:42`), so the replay is byte-identical in content.

## 2. Rejected requests traced the same way

All errors share one envelope `{"code", "message"}` built by `error_response` (`routes/errors.py:43-48`) from the catalog at `routes/errors.py:19-29`. The message is generic; nothing from the exception reaches the client.

### 2.1 401: missing, forged, expired or wrong-audience token

`GET /groups/1/portfolio` with a token signed by another secret.

1. Route `routes/portfolio.py:11-14`, decorator line 12.
2. `routes/auth.py:14-15`: header present and `Bearer`, so continue. Line 18 calls `verify`.
3. `auth.py:52-56`: PyJWT raises `InvalidSignatureError` (forged), `ExpiredSignatureError` (expired), `InvalidAudienceError` or `InvalidIssuerError`, `MissingRequiredClaimError`, or `DecodeError` (garbage). All subclass `jwt.InvalidTokenError`, caught at line 60 and re-raised as `InvalidToken`. An `alg: none` token is rejected because only HS256 is allowed (line 53).
4. `routes/auth.py:19-20` returns `error_response("UNAUTHORIZED")`: 401.

The view never runs, so the database is never touched. `tests/test_portfolio.py:78-89` proves it by giving the app an invalid database URL and still getting 401 for every rejected token case listed in `tests/test_auth.py:48-49`.

### 2.2 404: valid token, not a member of the group

`GET /groups/1/portfolio` as `g2-member`.

1. Authentication passes (section 2.1 steps 1-3).
2. `routes/portfolio.py:14` calls `read_portfolio` (`services/portfolio.py:10-28`).
3. `services/portfolio.py:13` opens a read-only REPEATABLE READ snapshot (`db/portfolio.py:10-20`). Line 14 asks for the subject's role in group 1 (`db/portfolio.py:23-28`, a join of `memberships` and `users` on the token's `sub`). `g2-member` has no row, so the role is `None` and line 15 raises `NotFound`.
4. `routes/errors.py:75-77`: 404 `NOT_FOUND`.

The same 404 is returned for an outsider, an unknown subject, a missing group, and a resource in another group, so a caller cannot probe which groups exist (`tests/test_portfolio.py:46-52`). The proposal service does the same check in `_authorize` (`services/proposals.py:187-190`).

### 2.3 403: member without the approver role

`POST /groups/1/proposals/1/commit` as `g1-member`.

1. Authentication passes.
2. `routes/proposals.py:31` calls `authorize_commit`, which calls `_authorize(..., approver=True)` (`services/proposals.py:98-104`).
3. `_authorize` (line 187-192): the role is `member`, so the membership check at 189 passes but line 191-192 raises `Forbidden`.
4. `routes/errors.py:59-61`: 403 `FORBIDDEN`.

The body has not been parsed and no key has been claimed. The same key can later be used by a real approver.

### 2.4 Anything else

- Schema-invalid body: `InvalidRequest` → `routes/errors.py:67-69` → 400.
- Framework errors (405, 413, 415, ...): `routes/errors.py:83-85` folds them into the catalog through `framework_code` (line 51-55, table at 34-40), so no status outside the contract is returned (D-0029).
- Unexpected exception: `routes/errors.py:87-91` logs the stack trace server-side and returns 500 `INTERNAL_ERROR`. Debug is off unless `CLEARFOLIO_DEBUG=1` (`app.py:24`; Compose sets `"0"` at `compose.yaml:34`), and `PROPAGATE_EXCEPTIONS=False` (`app.py:26`) keeps Flask from re-raising. Even with debug on, the envelope is returned (`tests/test_app_skeleton.py:151`).

## 3. What each protection prevents

Three mechanisms protect the commit. Each one stops a different failure; none of the three is redundant. The evidence is `tests/run_races.py` (about 3 seconds) and `docs/concurrency-evidence.md`.

### 3.1 The row lock: lost updates between concurrent commits

`SELECT ... FOR UPDATE` at `db/proposals.py:63-65`.

Without it, two approvers committing two different BUY 8 C proposals against CAD100 both read CAD100, both pass the cash check, and both write "CAD20, 8 C, version 1". Two ledger rows record CAD160 of spending while the portfolio shows CAD20; the ledger implies -CAD60. The unsafe control reproduces this deterministically: `tests/unsafe_adapter.py:31-33` skips the lock, and a barrier at line 35-40 holds both requests after their checks and before their writes. The `cash_cents >= 0` constraint does not catch it, because each stale write is non-negative.

With the lock, the second transaction waits at line 63-65 until the first commits. Under READ COMMITTED, every statement takes a fresh snapshot, so the re-read at `db/proposals.py:66` and the proposal reload at `services/proposals.py:154` see the first commit's result. `tests/test_commit_concurrency.py:17-63` holds the first commit inside its transaction and checks in `pg_stat_activity` that the second is blocked on the `FOR UPDATE`.

The lock alone would already stop the oversell: the second request would see CAD20 and fail with `INSUFFICIENT_CASH`. It cannot stop an approval of an outdated analysis. That is the version check's job.

### 3.2 The version check: approving an analysis that is out of date

`services/proposals.py:162-163` (expected version) and `169-170` (the scenario's analyzed version).

A scenario is computed and read in one request, and the commit comes in a later request after the approver has looked at the numbers. No lock is held across that gap (ADR-0006). The approver sends the version they reviewed as `expectedVersion`. If any commit happened in between, the version moved, and the commit is rejected with 409 `STALE_PORTFOLIO` and `currentVersion`, even if cash would still be enough. The approver must request a new scenario, review it, and commit with a new key (ADR-0006).

In race case 1 (two proposals, two keys) the loser gets `STALE_PORTFOLIO` with `currentVersion: 1`, because the version check comes before the cash check. The version alone would not be safe without the lock: under READ COMMITTED both transactions could read version 0 and both pass, because the `UPDATE` at `db/proposals.py:105-108` does not say `WHERE version = expected`.

### 3.3 The idempotency record: executing one request twice

`claim_key` at `db/proposals.py:68-85` and `save_outcome` at `db/proposals.py:87-92`, used at `services/proposals.py:128-145`.

A client whose response was lost (timeout, dropped connection) resends the same commit. Without a stored outcome, the resend would either execute again or return a confusing 409. With it, the same key, method, path and body bytes return the original status and body, including the original `transactionId`. A different request under an existing key is 409 `IDEMPOTENCY_KEY_REUSED`.

Concurrent duplicates are handled by the unique index. The second `INSERT ... ON CONFLICT DO NOTHING` (line 70-76) waits on the first claimant's uncommitted row. If the first commits, the insert does nothing and the follow-up `SELECT` (line 80-85, a fresh READ COMMITTED snapshot) reads the stored outcome: race case 3 returns two identical 201s with one ledger row. If the first rolls back, the waiter's insert succeeds and it runs the commit itself (`tests/test_idempotency.py:212`).

The claim happens **before** the lock (line 128 vs 153) so that a replay never waits for, or is judged by, later portfolio state: a stored 201 replays as 201 even after the portfolio moved on (`tests/test_idempotency.py:38`).

### 3.4 Case 2 and the backstop

Race case 2 (one proposal, two keys) is stopped by the lock plus the proposal reload: the loser sees the proposal COMMITTED at `services/proposals.py:160-161`. `UNIQUE (proposal_id)` on the ledger (`001_core.sql:62`) is a database backstop for the same rule (ADR-0003, D-0022).

### 3.5 Deadlock retry

PostgreSQL can abort one of two transactions with SQLSTATE 40P01. `db/proposals.py:30-31` turns that into `TransactionDeadlocked`, and `services/proposals.py:109-115` reruns the whole unit of work at most three times. Serialization failures (40001) cannot happen under READ COMMITTED, so they are not retried (D-0026); if they did occur, psycopg's `SerializationFailure` is an `OperationalError` and becomes 503. `tests/test_commit_concurrency.py:98-129` injects both.

## 4. Live-change drills

Do each on a throwaway branch that is never merged:

```bash
git switch -c drill/response-field
```

When done: `git switch main` and `git branch -D drill/response-field`. Each drill below was tried on a scratch copy of this commit, and the failing tests listed are the ones actually observed.

### Drill 1: add a response field

Add `groupName` (the `groups.name` column, "Group 1") to `GET /groups/{g}/portfolio`.

Order: contract, then a failing test, then the code. The route does not change, which is the point of the layering.

| File | Change |
| --- | --- |
| `contracts/clearfolio-openapi.yaml:454-464` | In `Portfolio`, add `groupName` to `required` and `groupName: { type: string, minLength: 1 }` to `properties`. `additionalProperties: false` (line 457) means the field must be in the contract or every portfolio response fails validation |
| `tests/test_portfolio.py:33-36` | Add `"groupName": "Group 1"` to the expected body. Run `python3 -m pytest tests/test_portfolio.py`: it fails (red) |
| `clearfolio/db/portfolio.py` | Add `group_name(conn, group_id)` running `SELECT name FROM groups WHERE id = %s`. Do not change `load_portfolio`'s return tuple: `db/proposals.py:59` and `:66` and `services/proposals.py:58` and `:158` unpack it |
| `clearfolio/services/portfolio.py:6,20-26` | Import `group_name` and add `"groupName": group_name(conn, group_id)` to the dict. It runs inside the same REPEATABLE READ snapshot (line 13) |
| `clearfolio/routes/portfolio.py` | No change |

Run `python3 -m pytest`. These also hard-code the portfolio body and need the field: `tests/test_commit.py:48-50` (`"Group 2"`), `tests/test_contract.py:246-251`, `tests/race_harness.py:143-146` and `:205-208`, `scripts/run_restart.py:93`. Observed before those edits: 16 failures in `test_portfolio`, `test_commit`, `test_contract`, `test_races`, `test_restart_harness` and `test_conformance`.

Proof: `tests/test_portfolio.py:29-37` passes and validates the new body against the contract (line 37); `python3 -m pytest -m dod5` and `python3 tests/run_conformance.py` pass.

### Drill 2: tighten an authorization check

Make requesting a scenario approver-only (members can still draft and read).

| File | Change |
| --- | --- |
| `tests/test_scenarios.py` | Write the test first: `g1-member` gets 403 `FORBIDDEN` from `POST /groups/1/proposals/{p}/scenarios`, validated with `validate_response` |
| `contracts/clearfolio-openapi.yaml:116-117,141-143` | Change the description from "Members and approvers" and add a `"403"` response (copy `:236-244`) |
| `tests/test_contract.py:58-63` | Add `"403": {"FORBIDDEN"}` to the scenario operation's `EXPECTED_ERRORS`; `test_operation_declares_exactly_its_error_codes` checks the contract against this table |
| `clearfolio/services/proposals.py:48` | `self._authorize(session, group_id, subject, approver=True)` |
| `clearfolio/routes/errors.py:59-61` | No change: `Forbidden` already maps to 403 |

Then fix the callers that requested scenarios as a member. Changing only line 48 made dozens of tests fail across `test_scenarios`, `test_idempotency`, `test_races`, `test_restart_harness` and `test_hostile_input`, all with `Scenario failed: HTTP 403` in setup. They come from a few helpers: the default `subject` of `request_scenario` and `ready` (`tests/test_scenarios.py:34,39`), `prepared` (`tests/test_commit.py:20`), `prepare_case` (`tests/race_harness.py:31,33`), and the live checks in `tests/conformance.py:117-120`, which also need a new 403 check, because the conformance run fails for any declared status it does not exercise. Some `test_scenarios` cases assert that a member can request a scenario; change them to an approver.

Proof: your new test, `python3 -m pytest -m dod4`, `python3 tests/run_conformance.py`, then the full suite. The lesson is that an authorization rule is one line in the service (`_authorize`), while the contract and its tests are what make the change visible to clients.

### Drill 3: change the isolation level

Change `clearfolio/db/proposals.py:28` from `READ COMMITTED` to `REPEATABLE READ` and see what breaks.

Run `python3 -m pytest tests/test_commit_concurrency.py tests/test_races.py tests/test_idempotency.py`. Observed: 14 failures.

- `test_waiter_reloads_proposal_and_version_after_portfolio_lock` (`tests/test_commit_concurrency.py:19`): the waiter gets 503 instead of 409. Under REPEATABLE READ the snapshot is taken at the transaction's first query (the membership read at `services/proposals.py:122`). When the `FOR UPDATE` wait ends and the row has changed since that snapshot, PostgreSQL aborts with 40001 instead of returning the new row. `SerializationFailure` is an `OperationalError`, so `db/proposals.py:32-33` reports it as unavailable.
- The deadlock tests (`:100`, `:121`) fail because the injected trigger itself checks for `read committed` (`tests/test_commit_concurrency.py:73-75`).
- All three protected races and the same-key test fail for the same 40001 reason. The same-key insert hits a row that is invisible to the snapshot and aborts.
- The unsafe control also "fails" (`tests/test_races.py:26`): REPEATABLE READ detects the concurrent update and aborts the second writer, so the oversell does not happen. REPEATABLE READ is safe, but it reports a business conflict as a 503.

To adopt it properly you would retry on 40001 as well (`services/proposals.py:113`), keep the 409s by re-deciding on retry, and update ADR-0003 and D-0026. The proof that READ COMMITTED is what the design relies on is `python3 -m pytest -m dod1`.

## 5. Questions you should be able to answer

Each has a pointer to where the answer is.

**Architecture**

1. Why do routes never import `clearfolio.db`, and how is that enforced? (`routes/__init__.py:3`, `tests/test_layering.py:43-77`, planted cases at `:89-130`)
2. Where is the transaction boundary, and why is it in the service and not the route or the repository? (`services/proposals.py:120`, ADR-0003, Ch. 6 p7)
3. What does `create_app` do that `build_app` does not, and why is the database work kept out of `create_app`? (`app.py:20-42`, `wsgi.py:1-21`)
4. Why does request validation read the OpenAPI file instead of hand-written checks? (`validation.py:12-22`, Ch. 2 §2.8)
5. How would you swap PostgreSQL for another store? What is the seam? (`app.py:20,32`, `db/proposals.py:14-33`)

**Commit and concurrency**

6. Walk through a commit from the header to the ledger row. (section 1)
7. What does `FOR UPDATE` lock, for how long, and what does the second transaction see when it wakes up? (`db/proposals.py:61-66`, section 3.1)
8. Why both a lock and a version? Give a case each one catches that the other does not. (section 3.1-3.2)
9. Why READ COMMITTED and not REPEATABLE READ or SERIALIZABLE? (drill 3, ADR-0003)
10. Why is the key claimed before the lock? (`services/proposals.py:128` vs `:153`, section 3.3)
11. What happens when two requests with the same key arrive at the same moment? (`db/proposals.py:68-85`)
12. Which failures bind the key and which do not, and why? (`services/proposals.py:139-147`, ADR-0005)
13. How does the oversell demonstration work, and why is the non-negative constraint not enough to catch it? (`tests/unsafe_adapter.py`, `tests/race_harness.py:168-223`)
14. What is retried, how many times, and what does the client see after the third deadlock? (`services/proposals.py:106-115`, D-0030)
15. Why does race case 1 end in `STALE_PORTFOLIO` and case 2 in `PROPOSAL_ALREADY_COMMITTED`? (`services/proposals.py:160-163`)

**Authentication and authorization**

16. What does the token prove, and what does it deliberately not carry? (`auth.py:49-61`, ADR-0004)
17. Why is the role read from the database on every request, including replay? (`services/proposals.py:122,187-192`, `tests/test_idempotency.py:120`)
18. Why 404 and not 403 for an outsider? (`services/proposals.py:189-190`, Ch. 8 p7)
19. What does `algorithms=["HS256"]` defend against? (`auth.py:53`, `tests/test_auth.py:29-30`)
20. Who can mint a token, and why is there no login endpoint? (`auth.py:38-47,64-71`, ADR-0004)

**Data and domain**

21. Why is money in integer cents, and where is it formatted? (`fixture.py:16-26`, `services/proposals.py:210-211`)
22. How are mean and volatility computed, and why divide by 60 and 59? (`risk.py:40-50`, `docs/risk-fixture-oracle.md`)
23. What do the two migrations contain, and how does the runner stop two workers applying the same step? (`db/migrate.py:29-48`, advisory lock line 31)
24. What happens on a restart, and what if the seed data is half there? (`db/seed.py:32-42,68-101`)
25. Why does the scenario endpoint return 202 when the result is already READY? (ADR-0002, `routes/scenarios.py:12-18`)

**Errors and operations**

26. How does a Python exception become a JSON error, and why can a stack trace never reach the client? (`routes/errors.py:58-91`, `app.py:24-26`)
27. Why is 405 reported as 404, and 413/415 as 400? (`routes/errors.py:31-40`, D-0029)
28. What does a log line contain and what is kept out of it? (`routes/request_log.py:1-60`)
29. What is the difference between `/health/live` and `/health/ready`? (`routes/health.py:15-24`, `db/health.py:6-17`)
30. Which of the ten done-checks proves what, and how do you run one alone? (`scripts/check_dod.py:24-34`, `python3 -m pytest -m dod4`)

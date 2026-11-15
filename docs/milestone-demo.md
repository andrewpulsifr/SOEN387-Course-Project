# Milestone demo

Stage 7 of `_internal/docs/stage-plan.md`. Monday Nov 16, 4:20-4:35 PM, ER 1162, in person. Fifteen minutes: up to five minutes of talk, then demo and questions. No slides. Everything below runs with Wi-Fi off once the pre-flight in section 5 is done.

Code references point at the same commit as `docs/code-walkthrough.md`; use that file for the line-by-line answers.

## 1. Opening sentence

> "First, what is not here today: the asynchronous scenario worker, the outbox, the separately deployed mock price provider and a custom client moved to Week 12, because the milestone asks for a running service over its published contract with the contended resource protected and authentication working, and those four pieces do not change that contract: the scenario endpoint already returns 202 with a status URL, so in Week 12 only the internals change."

Sources: `docs/milestone-brief.md` (deferral list and the outline's milestone row), ADR-0002.

## 2. Talk outline (5 minutes)

**Product (1 minute).** ClearFolio's Shared Paper Portfolio: a group shares one paper portfolio of fictional securities. Members draft BUY or SELL proposals and request a scenario that compares the current and proposed holdings (weights, mean daily return, volatility). Approvers commit a proposal against the portfolio version they reviewed. Every commit writes one ledger transaction. Two seeded groups, each with one member, two approvers and an outsider (`README.md:59-68`).

**Architecture (2 minutes).**

- Contract first: `contracts/clearfolio-openapi.yaml` defines the six group operations, two health endpoints and one error shape. Request validation reads the contract at runtime (`clearfolio/validation.py:12-22`), and the tests validate every response against it with `jsonschema`. Swagger UI is served from the same file, with its assets bundled so it works offline (`clearfolio/routes/docs.py`).
- Three layers: routes translate HTTP, services decide and own the transaction, a PostgreSQL data layer runs the SQL. Pure domain and risk functions in between. A test fails if a route imports the database layer (`tests/test_layering.py:81`).
- Flask, PostgreSQL 17, Docker Compose, gunicorn with debug off. Two ordered migrations and a non-destructive seed run before the server starts (`clearfolio/wsgi.py:17-21`).
- Auth: HS256 bearer tokens with issuer, audience and expiry, secret from the environment; a dev CLI mints them. The token says who you are; the database says what you may do in each group, checked on every request (ADR-0004).

**Hardest problem (2 minutes).** Two approvers committing at the same time against one shared cash balance.

- Without protection, both read CAD100, both buy CAD80, and the ledger records CAD160 spent while the portfolio shows CAD20. The non-negative constraint does not catch it. I reproduce that on purpose with a test-only adapter.
- Protection is three things, each for a different failure: a `SELECT ... FOR UPDATE` on the portfolio row serializes concurrent commits; an expected-version check rejects approval of an analysis that is out of date; and a durable idempotency record makes a retried request return the stored result instead of trading twice (ADR-0003, ADR-0005).
- The commit transaction is READ COMMITTED on purpose: after the lock wait, each statement sees the winner's committed row, so the loser gets a business 409 instead of a 503.

## 3. Demo script

Two windows: a terminal in the repo root with a large font, and a browser on <http://127.0.0.1:8000/docs>. Timings are targets.

### 3.1 Clean start (1 minute)

```bash
docker compose down -v
```

```bash
docker compose up -d --wait
```

Use no `--build` here: the image is built in pre-flight, and a build with Wi-Fi off can fail. Say: "Compose waits for the database healthcheck; the API applies two migrations and seeds in one transaction, then serves."

```bash
curl -s http://127.0.0.1:8000/health/ready
```

### 3.2 Show the seed (30 seconds)

```bash
docker compose exec -T db psql -U clearfolio -d clearfolio -c "SELECT version, name FROM schema_migrations ORDER BY version" -c "SELECT m.group_id, u.subject, m.role FROM users u LEFT JOIN memberships m ON m.user_id = u.id ORDER BY u.id"
```

Two migrations; per group one member, two approvers and an outsider with no membership. Group 1 has CAD100 and one A at version 0 (`clearfolio/db/seed.py:44-61`).

### 3.3 Tokens (30 seconds)

```bash
for s in g1-member g1-approver1 g1-approver2 g2-member; do echo "$s $(docker compose exec -T api python3 -m clearfolio.auth $s)"; done
```

Say: "Development CLI only. No login endpoint; anyone with the secret can mint, which is why it is not exposed over HTTP." (`clearfolio/auth.py:38-47`). Tokens last one hour.

### 3.4 Authorize in Swagger UI (30 seconds)

Click **Authorize**, paste the `g1-member` token (without `Bearer `), **Authorize**, **Close**. Point out that the lock icon comes from `bearerAuth` in the contract.

`GET /groups/{g}/portfolio`, g = 1: `cashCad "100.00"`, one A, `version 0`.

### 3.5 Proposal (30 seconds)

`POST /groups/{g}/proposals`, g = 1:

```json
{"side": "BUY", "securityId": "B", "quantity": 1}
```

201 with `proposalId: 1`, `state: DRAFT`, `draftVersion: 0`. A draft reserves nothing.

### 3.6 Scenario: 202, then READY (1 minute)

`POST /groups/{g}/proposals/{p}/scenarios`, g = 1, p = 1, body `{}`. 202 with `statusUrl` and the same `Location` header.

`GET /groups/{g}/scenarios/{s}`, g = 1, s = 1: `status: READY` on the first poll. Read out:

| | Current | Proposed |
| --- | --- | --- |
| Mean daily return | 0.00227 | 0.00505 |
| Volatility | 0.0481 | 0.00509 |

These match the hand-derived oracle in `docs/risk-fixture-oracle.md` (A and B are perfectly negatively correlated, so holding both cuts volatility). Say: "202 is the Week 12 contract; today the analysis finishes before the response, so the first poll is READY."

### 3.7 Commit (1 minute)

Still as `g1-member`, `POST /groups/{g}/proposals/{p}/commit`, g = 1, p = 1, `Idempotency-Key: demo-commit-1`:

```json
{"scenarioId": 1, "expectedVersion": 0}
```

403 `FORBIDDEN`: a member cannot commit. Nothing was stored for that key.

**Logout**, **Authorize** with the `g1-approver1` token, send the same request. 201: `transactionId 1`, `portfolioVersion 1`, `cashCad "0.00"`, one A and one B. `GET` the portfolio again: version 1.

### 3.8 Oversell reproduced, then prevented in three cases (1.5 minutes)

```bash
python3 tests/run_races.py 2>/dev/null | grep -E "^(Approver|Ledger spending|Unsafe|Protected case)"
```

About three seconds. Each case runs the real HTTP routes in a separate server against its own throwaway database; the demo database is never touched. Walk through the output:

- **Unsafe control:** two 201s, `Ledger spending: CAD160.00; displayed cash: CAD20.00; ledger-implied cash: -CAD60.00`. The test adapter skips the lock and holds both requests at a barrier after their checks (`tests/unsafe_adapter.py:31-40`).
- **Case 1, two proposals, two keys:** one 201, one 409 `STALE_PORTFOLIO` with `currentVersion: 1`.
- **Case 2, one proposal, two keys:** one 201, one 409 `PROPOSAL_ALREADY_COMMITTED`.
- **Case 3, same key twice:** two identical 201s with the same `transactionId`; one ledger row.

Every protected case ends with CAD20, eight C, version 1 and exactly one ledger row, checked against the ledger and not just the balance.

### 3.9 401, 403, 404 and a forged token (1 minute)

In the terminal:

```bash
curl -s -w ' %{http_code}\n' http://127.0.0.1:8000/groups/1/portfolio
```

401, no token.

```bash
curl -s -w ' %{http_code}\n' http://127.0.0.1:8000/groups/1/portfolio -H "Authorization: Bearer $(docker compose exec -T -e CLEARFOLIO_TOKEN_SECRET=forged-secret-that-is-at-least-32-bytes-long api python3 -m clearfolio.auth g1-approver1)"
```

401, forged: a well-formed token for a real approver, signed with the wrong secret.

```bash
curl -s -w ' %{http_code}\n' http://127.0.0.1:8000/groups/1/portfolio -H "Authorization: Bearer $(docker compose exec -T -e CLEARFOLIO_TOKEN_AUDIENCE=another-service api python3 -m clearfolio.auth g1-approver1)"
```

401, wrong audience.

```bash
curl -s -w ' %{http_code}\n' http://127.0.0.1:8000/groups/1/portfolio -H "Authorization: Bearer $(docker compose exec -T api python3 -m clearfolio.auth g2-member)"
```

404, a valid group 2 member asking for group 1: other groups are invisible, not forbidden. The 403 was shown in 3.7. Expired tokens are in `scripts/demo_curl.sh` and in `tests/test_auth.py:48-56`.

### 3.10 Idempotent replay (1 minute)

Back in Swagger, still as `g1-approver1`: send the exact commit from 3.7 again (same key, same body). The same 201 with `transactionId 1`; no second trade (`GET` the portfolio: still version 1).

Change the body to `"expectedVersion": 1`, keep `demo-commit-1`: 409 `IDEMPOTENCY_KEY_REUSED`.

Optional, if time: keep the original body with a new key `demo-commit-2`: 409 `PROPOSAL_ALREADY_COMMITTED`. Or send `{"side": "HOLD", "securityId": "B", "quantity": 0}` to create a proposal: 400 in the JSON error shape, no stack trace.

### 3.11 Fallback

If Swagger UI misbehaves, run the whole flow from a clean start in the terminal:

```bash
sh scripts/demo_curl.sh
```

It prints every request, status and body for 3.4 to 3.10 except the race command (run 3.8 as above). It needs `jq` (present on this Mac at `/usr/bin/jq`).

## 4. Likely questions

**Why Flask when the proposal said FastAPI?** To reuse the structure and workflow I already understood from Assignment 2, so I can explain every line. The contract did not change. (ADR-0001)

**Why 202 if the result is ready immediately?** The contract is the Week 12 contract. Week 12 adds the worker and outbox behind the same 202 and status URL; clients do not change. The status enum already has QUEUED, RUNNING and FAILED. (ADR-0002, accepted design §3)

**Why both a row lock and a version check?** The lock serializes commits running at the same moment. The version covers the gap between reviewing a scenario and approving it, where no lock is held: if the portfolio changed, the approval is rejected even if cash is still enough. Neither covers the other's case. (ADR-0003, walkthrough §3)

**Why READ COMMITTED?** After waiting on `FOR UPDATE`, each statement takes a fresh snapshot and sees the winner's commit, so the service can re-check and return a precise 409. Under REPEATABLE READ the waiter is aborted with a serialization failure instead, which would surface as 503 unless retried. Assignment 2's REPEATABLE READ is used here only for read-only snapshots. (ADR-0003, ADR-0006, walkthrough drill 3)

**What do you retry?** Only deadlocks (SQLSTATE 40P01), the whole transaction, at most three times; then 503 with the key unbound so the client can retry. (D-0026, D-0030, `clearfolio/services/proposals.py:106-115`)

**How is the idempotency key scoped, and what is stored?** Per group. It binds the method, the proposal path and the exact body bytes (token excluded). Business outcomes, 201 and 409, are stored in the same transaction as the trade; 400, 401, 403, 404 and 5xx are not. Keys are kept for the database's lifetime. Replay still re-checks the caller's current role. The course example uses 422 for a reused key; the proposal mandates 409. (ADR-0005, D-0031)

**Why is the key claimed before the lock?** So a replay returns the stored result without waiting for the portfolio lock or being judged by later portfolio state, and so two concurrent requests with one key queue on the unique index. (accepted design §2 step 3, `docs/concurrency-evidence.md`)

**How do you know the oversell demo is real and not staged?** It runs the real routes and the real service; only the persistence adapter differs, injected through the app factory, and production config cannot select it. A barrier makes the timing deterministic instead of hoping for a race. The proof is ledger reconciliation: CAD160 spent, CAD20 shown. (D-0011, D-0020, `tests/test_races.py:16`)

**Why HS256 and not RS256 like the course example?** One service both mints (dev only) and verifies, so a shared secret is simpler. The course notes warn that whoever has the secret can mint, which is why minting is a CLI and never an endpoint. The algorithm is pinned, the secret must be at least 32 bytes, and issuer, audience and expiry are required. (ADR-0004, Ch. 8 p3, p6-7)

**Why does the role come from the database and not the token?** So revoking an approver takes effect immediately, even while their token is still valid, including for replays. (ADR-0004, `tests/test_portfolio.py:65`, `tests/test_idempotency.py:120`)

**Why 404 for outsiders instead of 403?** 403 would confirm the group exists. Outsiders, unknown subjects and missing groups all get the same 404. 403 is only for a member of the group who lacks the approver role. (accepted design §2, D-0027 B8)

**What happens if an approver approves an old scenario?** 409 `STALE_PORTFOLIO` with `currentVersion`. They request a new scenario, review it and commit with a new key. There is no automatic re-approval or queue; I compared this with how GitHub separates "branch behind" from "conflict". (ADR-0006)

**How did you check the risk numbers?** An independent derivation with exact fractions in `docs/risk-fixture-oracle.md`, not produced by the production code; the test compares to 1e-12. Mean divides by 60 returns, variance by 59, as the proposal says. (D-0012, D-0014, D-0019)

**What stops a stack trace leaking?** Debug is off unless explicitly enabled, `PROPAGATE_EXCEPTIONS` is false, and a catch-all handler logs the trace server-side and returns the 500 envelope. Framework errors such as 405, 413 and 415 are folded into the contract's catalog. (`clearfolio/app.py:24-26`, `clearfolio/routes/errors.py:83-91`, D-0029)

**Does data survive a restart?** Yes. The database is a named volume, migrations apply each step once under an advisory lock, and the seed never overwrites existing rows; a half-seeded database stops startup with a clear error. `scripts/run_restart.py` commits, restarts the database container and compares everything. (D-0017, `clearfolio/db/seed.py:24-42`)

**How did you use AI tools, and what did they get wrong?** The plan, grill decisions, ADRs and tickets were mine to approve; coding agents (Claude Code, with Codex as a fallback for #6 to #17) implemented tickets one at a time on `main`, each with tests and a review. Every fixed review finding is in the journal as an `ai-correction` entry. Examples: a key pattern that accepted a trailing newline because `jsonschema` uses `re.search` (X-0002); tests that used 2^63 for a 32-bit version column (X-0015); Swagger UI calling an outside validator host (X-0017). One was found by me rather than a review agent (X-0016).

**What is next for Week 12?** The worker and outbox behind the existing 202, the mock price provider as its own service with failure handling, the custom client, and one stability measure (timeout and retry or a circuit breaker). (`docs/milestone-brief.md`)

## 5. Pre-flight

**Sunday night or Monday morning, online:**

- [ ] `git pull` on `main`; `python3 -m pytest` green.
- [ ] `python3 -m pip install -r requirements.txt` on the host (the race command runs on the host).
- [ ] `docker compose build` and `docker compose pull db`, so `python:3.13-slim`, the API image and `postgres:17` are all local.
- [ ] `python3 scripts/check_dod.py`: all ten checks PASS (it uses `--build`, so run it online).
- [ ] `.env` exists (`cp -n .env.example .env`).

**Full run with Wi-Fi off (the rehearsal):**

- [ ] Wi-Fi off. `docker compose down -v`, then `docker compose up -d --wait` (no `--build`). Ready returns 200.
- [ ] Run section 3 end to end in Swagger UI and time it. In the browser's network tab, no request goes to any host other than 127.0.0.1.
- [ ] `python3 tests/run_races.py` passes offline.
- [ ] `docker compose down -v`, `docker compose up -d --wait`, then `sh scripts/demo_curl.sh` passes offline.
- [ ] Finish with `docker compose down -v` and `docker compose up -d --wait`, so the demo starts from a clean seed.

**At 4:00 PM:**

- [ ] Laptop charged, Docker Desktop running, stack up and ready.
- [ ] Mint tokens less than an hour before the demo (they expire after one hour).
- [ ] Terminal in the repo root with a large font; Swagger UI open; `docs/code-walkthrough.md` open for questions.
- [ ] Swagger UI remembers the last token (`persistAuthorization`, `clearfolio/routes/docs.py:36`): log out before the demo so you start as `g1-member`.
- [ ] Fallback ready: `scripts/demo_curl.sh` and the race command in shell history.

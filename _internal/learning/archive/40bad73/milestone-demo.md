# Present the ClearFolio milestone

**Goal:** demonstrate the published contract, protected shared portfolio, and working authorization, with the next action visible at each step.

**When:** Monday 16 November 2026, 4:20–4:35 PM, ER 1162, in person. No slides. **Budget:** talk 5 minutes, demo 7 minutes, questions 3 minutes. These are rehearsal targets; adjust after timing a full run.

**Code snapshot:** `40bad73`. The [walkthrough](code-walkthrough.md) explains the implementation. This cue sheet keeps preparation and long answers outside the live sequence.

| Before starting | During the demo | If interrupted |
| --- | --- | --- |
| Complete section 1 while online, then rehearse offline | Follow section 3 in order | Read the role and state beside the next action |
| Build images before Wi-Fi is off | Keep terminal and Swagger visible | Use section 4 for state recovery |

## 1 Prepare before presenting

> **Key idea:** build and install while online. The live start uses existing images and never adds `--build`.

### Online preparation

- [ ] Confirm the intended `main` revision. Before pulling, check for uncommitted work; do not overwrite it.
- [ ] `.env` exists, copied from `.env.example` if needed.
- [ ] Install host Python packages; the race command runs on the Mac.

```sh
python3 -m pip install -r requirements.txt
```

- [ ] Run `python3 -m pytest` and confirm the full suite is green.
- [ ] Build the API image and pull the database image while online.

```sh
docker compose build
docker compose pull db
```

- [ ] Run the complete done-check runner. **This resets the Compose demo volume** and uses `--build`; use it during preparation.

> **Consequence:** `check_dod.py` resets the Compose demo volume. Run it during preparation, before preserving any live demo state.

```sh
python3 scripts/check_dod.py
```

Expect all ten checks to PASS. Images for the API and PostgreSQL 17 must be local before the offline rehearsal.

### Offline rehearsal

- [ ] Turn Wi-Fi off. Reset the disposable demo with `docker compose down -v`, then start with `docker compose up -d --wait`.
- [ ] Follow section 3 in Swagger and time the talk and demo. Its network tab should show only the local host.
- [ ] Run `python3 tests/run_races.py` offline. It uses disposable databases and checks that demo rows do not change.
- [ ] From another clean seed, run `sh scripts/demo_curl.sh` offline. It requires `jq` and changes group 1 demo state.
- [ ] Reset to a clean seed again, ready for the live run. Each `down -v` deletes the demo database volume.

### At 4 PM

- [ ] Laptop charged; Docker Desktop running; stack ready.
- [ ] Terminal at the repository root with a large font; browser at [local Swagger](http://127.0.0.1:8000/docs).
- [ ] Tokens are less than an hour old. They expire after one hour.
- [ ] Log out of Swagger's saved authorization so the first portfolio read uses `g1-member`.
- [ ] Keep this cue sheet, the [walkthrough](code-walkthrough.md), and the fallback command open.

**Next:** rehearse the short talk, then begin the demo from its clean starting state.

## 2 Give the five minute talk

### Opening and product first minute

> ClearFolio lets a group review and approve trades in one shared paper portfolio. Today I will show the running service, its published contract, and safe concurrent commits. The asynchronous worker and outbox, separate mock price provider, and custom client move to Week 12; the 202 and status-URL interaction is already in place.

Members draft BUY or SELL proposals and request a scenario comparing current and proposed holdings, mean return, and volatility. Approvers commit the version they reviewed. Each successful commit writes one ledger transaction. There are two seeded groups.

**Source:** [milestone brief](../../docs/milestone-brief.md), [ADR 0002](../../docs/adr/0002-synchronous-scenario-analysis.md).

### Architecture next two minutes

Say these in order while pointing to the contract or code:

1. **Contract:** OpenAPI defines six group operations, two health endpoints, and a shared error model. Runtime validation and response tests use it. Swagger assets are bundled for offline use.
2. **Layers:** routes translate HTTP; services own domain decisions and transactions; the PostgreSQL data layer runs SQL. Pure trade and risk functions avoid Flask and SQL.
3. **Startup:** Flask, gunicorn with debug off, PostgreSQL 17, and Compose. Migrations and non-destructive seeding run before serving.
4. **Identity:** an HS256 token says who the caller is. Current database membership decides what the caller may do in a group, including during replay.

**Open if asked:** [OpenAPI](../../contracts/clearfolio-openapi.yaml), [`create_app`](../../clearfolio/app.py#L20), [`build_app`](../../clearfolio/wsgi.py#L17), [ADR 0004](../../docs/adr/0004-token-identity-and-database-authorization.md).

### Hardest problem final two minutes

Two approvers can each read CAD100 and each try to spend CAD80. Without protection, two ledger rows record CAD160 while a stale balance write displays CAD20. The unsafe test adapter makes this happen deterministically.

| Protection | Say |
| --- | --- |
| Row lock | Commits for one portfolio decide one at a time. |
| Version | Approval is rejected if the reviewed analysis is obsolete. |
| Idempotency record | An exact retry returns the stored result without trading again. |

READ COMMITTED lets the waiting commit re-read the winner's state and return a business 409. See [ADR 0003](../../docs/adr/0003-portfolio-lock-and-version.md) and [ADR 0005](../../docs/adr/0005-durable-idempotency-outcomes.md).

**Next:** move to the terminal and start the seven-minute demo.

## 3 Run the demo in the required order

**State strip:** group `1`; member `g1-member`; approver `g1-approver1`; clean portfolio version `0`; first proposal `1`; first scenario `1`; commit key `demo-commit-1`.

IDs below assume this exact sequence on a clean seed. If a response returns another ID, use that returned value. Do not repeatedly submit POSTs while navigating Swagger.

### Step 1 Start clean target 0 to 45 seconds

**Do in the terminal:** reset the disposable demo volume, then start from images built during preparation.

> **Consequence:** `down -v` deletes the demo database.

```sh
docker compose down -v
docker compose up -d --wait
curl -s http://127.0.0.1:8000/health/ready
```

> **Expect:** readiness 200.

**Say:** “Compose waits for PostgreSQL; startup applies two migrations and seeds before serving.”

### Step 2 Show the seed target 45 to 65 seconds

```sh
docker compose exec -T db psql -U clearfolio -d clearfolio -c "SELECT version, name FROM schema_migrations ORDER BY version" -c "SELECT m.group_id, u.subject, m.role FROM users u LEFT JOIN memberships m ON m.user_id = u.id ORDER BY u.id"
```

> **Expect:** two migrations; one member and two approvers per group; outsiders have no membership. Group 1 starts with CAD100, one A, version 0. See [`seed.py`](../../clearfolio/db/seed.py#L44).

### Step 3 Mint tokens target 65 to 95 seconds

Run each command and keep its output for the matching identity:

```sh
docker compose exec -T api python3 -m clearfolio.auth g1-member
docker compose exec -T api python3 -m clearfolio.auth g1-approver1
docker compose exec -T api python3 -m clearfolio.auth g2-member
```

**Say:** “Development CLI only; tokens last one hour. Whoever has the shared secret can mint, so this is not an HTTP login endpoint.”

### Step 4 Read as a member target 95 to 115 seconds

**Role:** `g1-member`. In Swagger, choose **Authorize**, paste that token without `Bearer `, authorize, and close.

**Do:** `GET /groups/1/portfolio`.

> **Expect:** 200, `cashCad: "100.00"`, one A, `version: 0`.

### Step 5 Draft target 115 to 135 seconds

**Role:** `g1-member`. **Do:** `POST /groups/1/proposals` with:

```json
{"side":"BUY","securityId":"B","quantity":1}
```

> **Expect:** 201, proposal `1`, DRAFT, `draftVersion: 0`.

**Say:** “A draft reserves nothing.”

### Step 6 Analyze target 135 to 175 seconds

**Role:** `g1-member`; proposal `1`. **Do:** `POST /groups/1/proposals/1/scenarios`, body `{}`.

> **Expect:** 202 with `scenarioId: 1`, a `statusUrl`, and the matching `Location` header. Follow the returned URL with GET; the first poll is READY at portfolio version 0.

| Metric | Current | Proposed |
| --- | --- | --- |
| Mean daily return | 0.00227 | 0.00505 |
| Volatility | 0.0481 | 0.00509 |

**Say:** “The independent oracle matches these results. Today analysis completes synchronously behind the 202 contract; Week 12 changes the internals.” See [risk oracle](../../docs/risk-fixture-oracle.md).

### Step 7 Reject then commit target 175 to 220 seconds

**First role:** `g1-member`. **Do:** `POST /groups/1/proposals/1/commit`, key `demo-commit-1`, body:

```json
{"scenarioId":1,"expectedVersion":0}
```

> **Expect:** 403 `FORBIDDEN`; no new key outcome stored.

**Switch role:** log out in Swagger, then authorize as `g1-approver1`. Send the same path, key, and exact body bytes.

> **Expect:** 201, transaction `1`, portfolio version `1`, `cashCad: "0.00"`, one A and one B. GET the portfolio: still version 1.

> **Warning:** keep this original body and key for step 10. Replay compares exact body bytes, including whitespace.

### Step 8 Show all four races target 220 to 280 seconds

**Do in the terminal:** the host Python dependencies and Compose database must be available.

```sh
python3 tests/run_races.py
```

> **Expect:** the command exits successfully. The previous measured run took about three seconds; use the rest of this minute to explain the output. Each case has a disposable database; demo rows are checked for preservation.

| Case | Point to |
| --- | --- |
| Unsafe | Two 201s; CAD160 ledger spending, CAD20 displayed, ledger-implied −CAD60 |
| Two proposals and two keys | 201 plus 409 `STALE_PORTFOLIO` |
| One proposal and two keys | 201 plus 409 `PROPOSAL_ALREADY_COMMITTED` |
| Same key and body | Identical 201s, same transaction ID, one ledger row |

**Say:** “All protected cases reconcile to CAD20, eight C, version 1, one trade.” Their starting fixture differs from this demo's BUY 1 B.

### Step 9 Show identity and group rejection target 280 to 355 seconds

**No identity:** in the terminal:

```sh
curl -s -w ' %{http_code}\n' http://127.0.0.1:8000/groups/1/portfolio
```

> **Expect:** 401.

**Forged identity:** mint a token with another secret, then use it:

```sh
docker compose exec -T -e CLEARFOLIO_TOKEN_SECRET=forged-secret-that-is-at-least-32-bytes-long api python3 -m clearfolio.auth g1-approver1
```

Paste that output in Swagger and GET group 1 portfolio.

> **Expect:** 401. It has a real subject but an invalid signature.

**Wrong audience:** mint a correctly signed token intended for another service:

```sh
docker compose exec -T -e CLEARFOLIO_TOKEN_AUDIENCE=another-service api python3 -m clearfolio.auth g1-approver1
```

Authorize with that output and GET group 1 portfolio.

> **Expect:** 401.

**Wrong group:** authorize as `g2-member` and GET group 1 portfolio.

> **Expect:** 404. The member-without-approval 403 was shown in step 7.

**Next role:** restore `g1-approver1` for replay. Expired-token examples are in the fallback and automated auth tests; show them if asked.

### Step 10 Replay target 355 to 405 seconds

**Role:** `g1-approver1`; proposal `1`; key `demo-commit-1`.

**Do:** resend the original commit with exactly this body:

```json
{"scenarioId":1,"expectedVersion":0}
```

> **Expect:** the original 201, transaction `1`. GET the portfolio: still version `1`, with no second trade.

Change only `expectedVersion` to `1`, keeping the same key.

> **Expect:** 409 `IDEMPOTENCY_KEY_REUSED`.

**Optional if ahead:** original body with new key `demo-commit-2` returns 409 `PROPOSAL_ALREADY_COMMITTED`. A proposal with `side: "HOLD"` and `quantity: 0` returns 400 in the shared JSON envelope.

**Finish:** allow the remaining 15 seconds for navigation delays, then invite questions. Five minutes of talk plus seven minutes of demo leaves three minutes for questions.

## 4 Recover without guessing the state

**If Swagger is unavailable:** the fallback repeats the mutating flow, so first deliberately reset the disposable demo.

> **Consequence:** This deletes the current demo trades and starts again; it does not resume step 7.

```sh
docker compose down -v
docker compose up -d --wait
sh scripts/demo_curl.sh
```

> **Expect:** requests, statuses, and bodies for the portfolio, draft, scenario, commit, replay, and error cases. It also covers forged, wrong-audience, and expired tokens. It requires `jq`. It does not run the races; run `python3 tests/run_races.py` separately. The fallback's replay uses the same stored body variable to preserve exact bytes.

**If interrupted mid-flow:** GET the portfolio and check its version. Check the proposal's state and use the IDs returned earlier. If it is COMMITTED and the original key/body are available, continue with replay. If the state is uncertain, use the deliberate clean restart above rather than guessing IDs.

**If a token expired:** mint a fresh token for the same identity and authorize again. Tokens are excluded from idempotent request identity; current database permissions are still checked.

**If readiness or the race command fails:** inspect the visible error. The race command needs the host packages and database; the browser alone cannot supply them. Do not hide failed output with a pipeline.

## 5 Answer likely questions

Use the short answer first. Open the source only when more detail is useful.

<details>
<summary>Why Flask rather than the proposal's FastAPI</summary>

The chosen stack reuses the Assignment 2 structure and workflow while preserving the contract. See [ADR 0001](../../docs/adr/0001-flask-stack.md).

</details>

<details>
<summary>Why 202 when the scenario is ready immediately</summary>

The proposal requires the 202/status-URL interaction. The milestone computes synchronously; Week 12 can add a worker and outbox behind that interaction. QUEUED, RUNNING, and FAILED already exist in the contract. See [ADR 0002](../../docs/adr/0002-synchronous-scenario-analysis.md).

</details>

<details>
<summary>Why both a lock and a version</summary>

The lock serializes overlapping commits; the version rejects an obsolete analysis reviewed across separate requests. No lock is held during human review. See [ADR 0003](../../docs/adr/0003-portfolio-lock-and-version.md).

</details>

<details>
<summary>Why READ COMMITTED and what is retried</summary>

After a lock wait, fresh statement snapshots let the service return a precise business 409. The service retries a whole transaction only for deadlock 40P01, at most three total attempts; exhaustion gives 503 with a new key unbound. A switch to REPEATABLE READ can introduce 40001 aborts that currently become 503. Read-only snapshots still use REPEATABLE READ. See [ADR 0003](../../docs/adr/0003-portfolio-lock-and-version.md), [ADR 0006](../../docs/adr/0006-refresh-analysis-and-approval.md), and [`commit`](../../clearfolio/services/proposals.py#L106).

</details>

<details>
<summary>How is idempotency scoped and what is stored</summary>

A key is unique per group. Method, path, and exact body bytes identify the request; token bytes do not. Authorized business 201 and 409 outcomes are stored atomically with the command and kept for the database lifetime. Validation, access, hidden-resource, and infrastructure failures do not bind a new key. Current role is checked before replay. Key reuse returns the proposal-mandated 409, adapting the course example's 422. See [ADR 0005](../../docs/adr/0005-durable-idempotency-outcomes.md).

</details>

<details>
<summary>Why claim the key before the portfolio lock</summary>

A replay returns the saved result without being judged against newer portfolio state; concurrent duplicates queue on the unique key insertion. See [`_commit_once`](../../clearfolio/services/proposals.py#L128) and [concurrency evidence](../../docs/concurrency-evidence.md).

</details>

<details>
<summary>How do you know the oversell is real</summary>

Real routes and service logic run against PostgreSQL. Only the injected test adapter changes; it skips the lock and holds both requests after checks with a barrier. Production config cannot select it. Ledger reconciliation proves the stale-write contradiction. See [unsafe adapter](../../tests/unsafe_adapter.py#L15), [`test_races.py`](../../tests/test_races.py#L16).

</details>

<details>
<summary>Why HS256 and why keep roles out of tokens</summary>

One service mints locally and verifies, so a shared secret simplifies configuration. Whoever holds it can mint; minting is CLI-only. Algorithm, issuer, audience, and time checks are strict. Database roles make revocation effective on the next request, including replay. This adapts Chapter 8's RS256 example. See [ADR 0004](../../docs/adr/0004-token-identity-and-database-authorization.md).

</details>

<details>
<summary>Why 404 for outsiders and 403 for a member</summary>

404 avoids revealing whether a hidden group exists. 403 says the caller belongs to this group but lacks the approver role for this action. See [`_authorize`](../../clearfolio/services/proposals.py#L187).

</details>

<details>
<summary>What should an approver do with an old scenario</summary>

After `STALE_PORTFOLIO`, request a fresh scenario, review it, and commit with a fresh key. There is no automatic approval or queue. See [ADR 0006](../../docs/adr/0006-refresh-analysis-and-approval.md).

</details>

<details>
<summary>How were the risk numbers checked</summary>

An independent exact-fraction derivation supplies the oracle; tests compare to 1e-12. There are 60 daily returns and sample variance divides by 59. See [risk oracle](../../docs/risk-fixture-oracle.md).

</details>

<details>
<summary>What stops stack traces leaking</summary>

Debug defaults off; exception propagation is disabled. Error handlers return the generic contract envelope and log unexpected details only server-side. Framework statuses are folded into the contract catalog. See [`errors.py`](../../clearfolio/routes/errors.py#L58), [`app.py`](../../clearfolio/app.py#L24).

</details>

<details>
<summary>Does data survive restart</summary>

The named volume persists; migrations are recorded under an advisory lock; seeding preserves existing rows and refuses partial initialization. The standalone restart harness commits, restarts the database container, and compares state and replay. It is separate from pytest because it restarts containers. See [`run_restart.py`](../../scripts/run_restart.py).

</details>

<details>
<summary>How were coding tools supervised and corrected</summary>

The owner approved the plan, decisions, ADRs, and tickets. Coding agents implemented tickets sequentially with tests and review. The journal records fixed findings as corrections, including a key regex accepting a trailing newline (X-0002), a version-range test using the wrong integer width (X-0015), and Swagger contacting an external validator (X-0017). X-0016 was found by the owner. See the [project journal](../../_internal/docs/project-journal.md).

</details>

<details>
<summary>What is next for Week 12</summary>

Worker and outbox, the separately deployed mock price provider, custom client, and a stability measure such as timeout/retry or a circuit breaker. The published scenario interaction is already in place. See [milestone brief](../../docs/milestone-brief.md).

</details>

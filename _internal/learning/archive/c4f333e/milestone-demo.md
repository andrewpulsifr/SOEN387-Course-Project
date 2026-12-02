# Present the ClearFolio milestone

**Goal:** demonstrate the published contract, the protected shared portfolio and working authorization, with the next action visible at each step.

**When:** Monday 16 November 2026, 4:20 to 4:35 PM, ER 1162, in person. No slides.

**Budget:** talk 5 minutes, demo 7 minutes, questions 3 minutes. These are rehearsal targets; adjust them after timing a full run.

**Code snapshot:** `c4f333e`. Main flow: workspace (`scripts/demo.py`, prices-demo-v2); backup: Swagger/curl on the ordinary stack (prices-v1). The [walkthrough](code-walkthrough.md) explains the implementation. This cue sheet keeps preparation and long answers outside the live sequence.

| Before starting | During the demo | If interrupted |
| --- | --- | --- |
| Complete section 1 while online, then rehearse offline | Follow section 3 in order | Read the role and state beside the next action |
| Build images before Wi-Fi is off | Keep the terminal and two workspace tabs visible | Use section 4 for state recovery |

## 1 Prepare before presenting

> **Key idea:** build and install while online. The live start uses existing images and never adds `--build`.

### Online preparation

- [ ] Confirm the intended `main` revision. Before pulling, check for uncommitted work and leave it in place.
- [ ] `.env` exists, copied from `.env.example` if needed.
- [ ] Install the host test stack. The race command runs on the Mac, and the browser tests need Chromium (about 300 MB, downloaded once).

```sh
python3 -m pip install -r requirements-test.txt
python3 -m pip install pytest-playwright
python3 -m playwright install chromium
docker compose up -d --wait db
```

- [ ] Run `python3 -m pytest` and confirm the full suite is green. Browser tests fail when a package or Chromium is missing; they never skip. `tests/test_demo_launcher.py` also needs Docker.
- [ ] Build the API image and pull the database image while online.

```sh
docker compose build
docker compose pull db
```

- [ ] Prepare the isolated demo once while online. It pulls `postgres:17` if missing and builds the demo API image.

```sh
python3 scripts/demo.py --prepare
```

- [ ] Run the complete done-check runner during preparation. It uses `--build`.

> **Consequence:** `check_dod.py` resets the Compose demo volume. Run it during preparation, before preserving any live demo state.

```sh
python3 scripts/check_dod.py
```

> **Expect:** all ten checks PASS. Images for the API and PostgreSQL 17 must be local before the offline rehearsal.

### Offline rehearsal

- [ ] Turn Wi-Fi off. Run `python3 scripts/demo.py --fresh` and follow section 3 in the workspace. Time the talk and the demo. The network tab should show only the local host.
- [ ] Start the ordinary stack too with `docker compose up -d --wait`. It serves the races and the Swagger backup on the `API_PORT` set in `.env`: 8000 by default, 8001 on this laptop. The demo project uses ports 8387 and 55387, so the two stacks do not clash.
- [ ] Run `python3 tests/run_races.py` offline. It needs the ordinary `db` on port 5432, uses disposable databases and checks that demo rows do not change.
> **Consequence:** each `docker compose down -v` below deletes the ordinary stack's database volume and its demo trades.

- [ ] Reset the ordinary stack with `docker compose down -v` and `docker compose up -d --wait`, then run `BASE=http://127.0.0.1:8001 sh scripts/demo_curl.sh` offline (leave out `BASE=` when `API_PORT` is 8000). It requires `jq` and changes group 1 demo state. Its output is now long, because every READY scenario carries its 61-point `history`.
- [ ] Reset the ordinary stack to a clean seed again for the backup.

> **Check:** the curl fallback passed on 16 November at `c4f333e`, with every expected status from readiness to the final portfolio. Re-run it once offline before relying on it.

### At 4 PM

- [ ] Laptop charged, Docker Desktop running.
- [ ] Run `python3 scripts/demo.py --fresh`. Its credentials last one hour, and a relaunch issues new ones.

> **Expect:** `ClearFolio demo ready at http://127.0.0.1:8387/` and a browser tab on the workspace.

- [ ] Have the ordinary stack up with `docker compose up -d --wait` for the races and the Swagger backup.
- [ ] Terminal at the repository root with a large font. Two browser tabs on the [workspace](http://127.0.0.1:8387/), both on Group 1: tab A on Profile `g1-member`, tab B on Profile `g1-approver2`.
- [ ] For the backup, reload local Swagger at `http://127.0.0.1:8001/docs` (or your `API_PORT`) so no authorization remains. Swagger keeps authorization in page memory only.
- [ ] Keep this cue sheet, the [walkthrough](code-walkthrough.md) and the fallback command open.

**Next:** rehearse the short talk, then begin the demo from its clean starting state.

## 2 Give the five minute talk

### Opening and product first minute

> ClearFolio lets a group review and approve trades in one shared paper portfolio. Today I'll show the running service, its published contract, safe concurrent commits, and a small workspace that uses the same six operations. The asynchronous worker and outbox and the separate mock price provider move to Week 12. The 202 and status-URL interaction is already in place.

Members draft BUY or SELL proposals and request a scenario comparing current and proposed holdings, mean return and volatility. Each READY scenario also stores a 61-point history: a growth index and a 20-return rolling volatility. Approvers commit the version they reviewed. Each successful commit writes one ledger transaction. There are two seeded groups.

**Source:** [milestone brief](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/milestone-brief.md), [ADR 0002](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0002-synchronous-scenario-analysis.md).

### Architecture next two minutes

Say these in order while pointing to the contract or code:

1. **Contract:** OpenAPI defines six group operations, two health endpoints and a shared error model. Runtime validation and response tests use it. Swagger assets are bundled for offline use.
2. **Layers:** routes translate HTTP. Services own domain decisions and transactions. The PostgreSQL data layer runs SQL. Pure trade and risk functions stay free of Flask and SQL.
3. **Client:** the workspace is plain HTML and JavaScript served at `/`. It calls the same six operations. `frontend/` holds no SQL, signing or permission logic, and `tests/test_frontend_boundary.py` enforces that.
4. **History:** the service computes the history once, at analysis, and stores it with the scenario. A read returns the stored values and never recalculates them.
5. **Startup:** Flask, gunicorn with debug off, PostgreSQL 17 and Compose. Migrations and non-destructive seeding run before serving.
6. **Identity:** an HS256 token says who the caller is. Current database membership decides what the caller may do in a group, including during replay.

**Open if asked:** [OpenAPI](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/contracts/clearfolio-openapi.yaml), [`create_app`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/app.py#L23), [`build_app`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/wsgi.py#L17), [ADR 0004](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0004-token-identity-and-database-authorization.md).

### Hardest problem final two minutes

Two approvers can each read CAD100 and each try to spend CAD80. Without protection, two ledger rows record CAD160 while a stale balance write displays CAD20. The unsafe test adapter makes this happen deterministically.

| Protection | Say |
| --- | --- |
| Row lock | Commits for one portfolio decide one at a time. |
| Version | Approval is rejected if the reviewed analysis is obsolete. |
| Idempotency record | An exact retry returns the stored result without trading again. |

READ COMMITTED lets the waiting commit re-read the winner's state and return a business 409. See [ADR 0003](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0003-portfolio-lock-and-version.md) and [ADR 0005](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0005-durable-idempotency-outcomes.md).

**Next:** move to the workspace and start the seven-minute demo.

## 3 Run the demo in the required order

**State strip:** workspace at `http://127.0.0.1:8387/`; group `1`; tab A starts as `g1-member`, tab B is `g1-approver2`; clean portfolio CAD 100.00, version `0`, A 1; fixture prices-demo-v2.

The workspace sends each request once per click.

**If a step shows another ID:** use the one on screen.

### Step 1 Launch and readiness | 0 to 30 s

**Do in the terminal:** show the launcher output from 4 PM, then check readiness.

```sh
curl -s http://127.0.0.1:8387/health/ready
```

> **Expect:** readiness 200, and the earlier `ClearFolio demo ready at http://127.0.0.1:8387/` line.

**Say:** "The launcher runs its own Compose project from images built while online. Startup applies the migrations and seeds before serving."

### Step 2 Read the portfolio as a member | 30 to 60 s

**Role:** tab A, Group 1, Profile `g1-member`.

**Do:** look at the portfolio section, or select **Refresh portfolio**.

> **Expect:** Group 1 portfolio **CAD 100.00, version 0**, holdings A 1, and the credential expiry time.

**Say:** "The page got short-lived demo credentials from the service at launch. It never signs anything itself."

### Step 3 Create a draft | 60 to 90 s

**Role:** tab A, `g1-member`.

**Do:** keep Side `BUY`, Security `B`, Quantity `1` and select **Create proposal**.

> **Expect:** "Proposal 1: BUY 1 B", State DRAFT, drafted at portfolio version 0.

**Say:** "A draft reserves nothing. The portfolio changes only when an approver commits."

### Step 4 Analyze | 90 to 170 s

**Role:** tab A, `g1-member`.

**Do:** select **Analyze proposal**.

> **Expect:** a READY scenario at analyzed version 0, with Current and Proposed tables, two charts and the date readout. The button now reads **Analyze again**.

**Do:** click the **Inspect a date** slider and press End to show the final date, 2026-10-31, in the readout.

> **Expect:** the readout shows the last two table rows for 2026-10-31.

| Metric (prices-demo-v2) | Current | Proposed |
| --- | --- | --- |
| Mean daily return | 0.000386 | 0.000701 |
| Volatility, 60 returns | 0.010113 | 0.007443 |
| Final growth index | 102.04 | 104.13 |
| Final rolling volatility, 20 returns | 0.007113 | 0.005461 |

**Say:** "These match an independent exact-fraction oracle. The history has 61 dated points, and the rolling line starts on September 21 because it needs 20 returns. It's a historical illustration, not a forecast."

**Source:** [history oracle](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/_internal/frontend/evidence/independent-history-oracle.md).

**Say:** "Analysis completes synchronously behind the 202 contract today. Week 12 changes the internals."

### Step 5 Commit as a member | 170 to 200 s

**Role:** tab A, `g1-member`.

**Do:** select **Commit proposal**.

> **Expect:** **"403 FORBIDDEN: approver required"** and a note that the key was not used. No receipt.

**Say:** "The token says who I am. The database says this member can't approve."

### Step 6 Commit a competing trade in tab B | 200 to 260 s

**Role:** tab B, Group 1, Profile `g1-approver2`.

**Do:** set Side `SELL`, Security `A`, Quantity `1`. Select **Create proposal**, **Analyze proposal**, then **Commit proposal**.

> **Expect:** a receipt with **CAD 200.00, version 1** and no holdings.

### Step 7 Stale approval and recovery in tab A | 260 to 330 s

**Role:** tab A. The BUY 1 B review from step 4 is still shown.

**Do:** choose Profile `g1-approver1`, then select **Commit proposal**.

> **Expect:** "409 STALE_PORTFOLIO: the portfolio changed after this review". The old tables stay under "Reviewed evidence kept: approval refused (409 STALE_PORTFOLIO)".

**Say:** "The version check refused a decision made on old evidence, and the page keeps that evidence visible."

**Do:** select **Analyze again**, then **Commit proposal**.

> **Expect:** a receipt with **CAD 100.00, version 2 and B 1**.

### Step 8 Replay the last commit | 330 to 350 s

**Role:** tab A, `g1-approver1`.

**Do:** select **Retry/replay last commit**.

> **Expect:** the same receipt, labelled "Replayed outcome", with the same transaction. The portfolio stays at version 2.

**Say:** "Same key, same body bytes, so the stored result comes back. Nothing trades twice."

### Step 9 Show all four races | 350 to 390 s

**Do in the terminal:** run the races. They use the ordinary Compose `db` on port 5432.

```sh
python3 tests/run_races.py
```

> **Expect:** the command exits successfully in about three seconds. Each case has a disposable database, and demo rows are checked for preservation.

| Case | Point to |
| --- | --- |
| Unsafe | Two 201s; CAD160 ledger spending, CAD20 displayed, ledger-implied −CAD60 |
| Two proposals and two keys | 201 plus 409 `STALE_PORTFOLIO` |
| One proposal and two keys | 201 plus 409 `PROPOSAL_ALREADY_COMMITTED` |
| Same key and body | Identical 201s, same transaction ID, one ledger row |

**Say:** "All protected cases reconcile to CAD20, eight C, version 1, one trade."

Their starting fixture differs from this demo's trades.

### Step 10 Show identity and group rejection | 390 to 410 s

**Role:** tab A.

**Do:** choose Profile Unauthenticated.

> **Expect:** "401 UNAUTHORIZED: no identity".

**Do:** choose Profile `g1-member`, then Group 2.

> **Expect:** "404 NOT_FOUND: not visible to g1-member".

**Say:** "401 means no identity. 404 hides whether a group I don't belong to exists. The member 403 was in step 5."

### Step 11 Open the contract | 410 to 420 s

**Do:** open [`/docs`](http://127.0.0.1:8387/docs) from the workspace.

> **Expect:** Swagger UI from bundled assets, showing the six operations.

**Finish:** invite questions. Five minutes of talk plus seven minutes of demo leaves three minutes for questions.

### If time or as backup: Swagger on the ordinary stack

Use this on the ordinary stack (prices-v1) if the workspace fails, or to show forged tokens and key reuse. Start from a clean seed. IDs assume this exact sequence: proposal `1`, scenario `1`, commit key `demo-commit-1`. Don't resubmit POSTs while navigating Swagger.

**Do in the terminal:** mint the tokens and keep each output.

```sh
docker compose exec -T api python3 -m clearfolio.auth g1-member
docker compose exec -T api python3 -m clearfolio.auth g1-approver1
docker compose exec -T api python3 -m clearfolio.auth g2-member
```

> **Expect:** one token per command.

**Say:** "This is a development CLI, and tokens last one hour. Whoever has the shared secret can mint, so the service has no HTTP login endpoint."

**Role:** `g1-member`.

**Do:** in Swagger, choose **Authorize**, paste that token without `Bearer `, authorize and close. Then send `GET /groups/1/portfolio`, then `POST /groups/1/proposals` with:

```json
{"side":"BUY","securityId":"B","quantity":1}
```

> **Expect:** 200 with `cashCad: "100.00"`, one A and `version: 0`, then 201 with proposal `1`, DRAFT, `draftVersion: 0`.

**Do:** `POST /groups/1/proposals/1/scenarios`, body `{}`, then GET the returned `statusUrl`.

> **Expect:** READY at portfolio version 0 with a 61-point `history`. On prices-v1 the summary values are:

| Metric (prices-v1) | Current | Proposed |
| --- | --- | --- |
| Mean daily return | 0.00227 | 0.00505 |
| Volatility | 0.0481 | 0.00509 |

See the [risk oracle](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/risk-fixture-oracle.md).

**Do:** reload `/docs`, authorize as `g1-approver1` and `POST /groups/1/proposals/1/commit` with key `demo-commit-1` and body:

```json
{"scenarioId":1,"expectedVersion":0}
```

> **Expect:** 201, transaction `1`, portfolio version `1`, `cashCad: "0.00"`, one A and one B.

> **Warning:** keep this original body and key for the replay. Replay compares exact body bytes, including whitespace.

**Forged identity:** mint a token with another secret and GET group 1 portfolio with it.

```sh
docker compose exec -T -e CLEARFOLIO_TOKEN_SECRET=forged-secret-that-is-at-least-32-bytes-long api python3 -m clearfolio.auth g1-approver1
```

> **Expect:** 401. It has a real subject but an invalid signature.

**Wrong audience:** mint a correctly signed token for another service and GET group 1 portfolio with it.

```sh
docker compose exec -T -e CLEARFOLIO_TOKEN_AUDIENCE=another-service api python3 -m clearfolio.auth g1-approver1
```

> **Expect:** 401.

**Do:** authorize as `g1-approver1` again and resend the original commit with the same key and body.

> **Expect:** the original 201, transaction `1`, with no second trade.

**Do:** change only `expectedVersion` to `1`, keeping the same key.

> **Expect:** 409 `IDEMPOTENCY_KEY_REUSED`.

**Optional if ahead:** the original body with new key `demo-commit-2` returns 409 `PROPOSAL_ALREADY_COMMITTED`. A proposal with `side: "HOLD"` and `quantity: 0` returns 400 in the shared JSON envelope.

## 4 Recover without guessing the state

**If the workspace says "401 UNAUTHORIZED: credential rejected":** the credentials expired or the launcher ran again. Rerun `python3 scripts/demo.py` and reload the page. Demo rows stay as they were.

**If the launcher reports "Port conflict":** another program holds the port. Run `python3 scripts/demo.py --api-port <free port>` and open the announced address.

**If you can't trust the workspace state:** run `python3 scripts/demo.py --fresh`. It deletes only the demo project's containers and volume, then starts from the seed.

**If the workspace is unavailable:** use the Swagger backup above, or the curl fallback on the ordinary stack. The fallback repeats the mutating flow, so first reset that stack deliberately.

> **Consequence:** this deletes the ordinary stack's demo trades and starts again.

```sh
docker compose down -v
docker compose up -d --wait
BASE=http://127.0.0.1:8001 sh scripts/demo_curl.sh
```

> **Expect:** requests, statuses and bodies for the portfolio, draft, scenario, commit, replay and error cases, including forged, wrong-audience and expired tokens. It requires `jq`. Scenario bodies are long because of `history`. It does not run the races; run `python3 tests/run_races.py` separately. The replay reuses the stored body variable to keep the exact bytes.

**If interrupted mid-flow in Swagger:** GET the portfolio and check its version. Check the proposal's state and use the IDs returned earlier. If it is COMMITTED and the original key and body are available, continue with replay. If the state is uncertain, use the deliberate clean restart above.

**If a Swagger token expired:** mint a fresh token for the same identity and authorize again. Tokens are excluded from idempotent request identity; current database permissions are still checked.

**If readiness or the race command fails:** read the visible error. The race command needs the host packages and the ordinary `db` on port 5432. Don't hide failed output with a pipeline.

## 5 Answer likely questions

Give the short answer first. Open the source only when more detail helps.

<details>
<summary>Why Flask rather than the proposal's FastAPI</summary>

The chosen stack reuses the Assignment 2 structure and workflow and keeps the contract. See [ADR 0001](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0001-flask-stack.md).

</details>

<details>
<summary>Why 202 when the scenario is ready immediately</summary>

The proposal requires the 202/status-URL interaction. The milestone computes synchronously; Week 12 can add a worker and outbox behind that interaction. QUEUED, RUNNING and FAILED already exist in the contract. See [ADR 0002](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0002-synchronous-scenario-analysis.md).

</details>

<details>
<summary>Why both a lock and a version</summary>

The lock serializes overlapping commits. The version rejects an obsolete analysis reviewed across separate requests. No lock is held during human review. See [ADR 0003](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0003-portfolio-lock-and-version.md).

</details>

<details>
<summary>Why READ COMMITTED and what is retried</summary>

After a lock wait, fresh statement snapshots let the service return a precise business 409. The service retries a whole transaction only for deadlock 40P01, at most three attempts in all; exhaustion gives 503 and leaves a new key unbound. A switch to REPEATABLE READ can introduce 40001 aborts that currently become 503. Read-only snapshots still use REPEATABLE READ. See [ADR 0003](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0003-portfolio-lock-and-version.md), [ADR 0006](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0006-refresh-analysis-and-approval.md) and [`commit`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L110).

</details>

<details>
<summary>How is idempotency scoped and what is stored</summary>

A key is unique per group. Method, path and exact body bytes identify the request; token bytes do not. Authorized business 201 and 409 outcomes are stored atomically with the command and kept for the database lifetime. Validation, access, hidden-resource and infrastructure failures do not bind a new key. Current role is checked before replay. Key reuse returns the proposal-mandated 409, adapting the course example's 422. See [ADR 0005](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0005-durable-idempotency-outcomes.md).

</details>

<details>
<summary>Why claim the key before the portfolio lock</summary>

A replay returns the saved result without being judged against newer portfolio state, and concurrent duplicates queue on the unique key insertion. See [`_commit_once`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L121) and [concurrency evidence](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/concurrency-evidence.md).

</details>

<details>
<summary>How do you know the oversell is real</summary>

Real routes and service logic run against PostgreSQL. Only the injected test adapter changes: it skips the lock and holds both requests after checks with a barrier. Production config cannot select it. Ledger reconciliation proves the stale-write contradiction. See [unsafe adapter](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/unsafe_adapter.py#L15), [`test_races.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/tests/test_races.py#L16).

</details>

<details>
<summary>Why HS256 and why keep roles out of tokens</summary>

One service mints locally and verifies, so a shared secret keeps configuration simple. Whoever holds it can mint; minting is CLI-only. Algorithm, issuer, audience and time checks are strict. Database roles make revocation effective on the next request, including replay. This adapts Chapter 8's RS256 example. See [ADR 0004](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0004-token-identity-and-database-authorization.md).

</details>

<details>
<summary>Where does the workspace get tokens</summary>

From `GET /demo/bootstrap`, which exists only in demo mode and answers only a loopback Host. The launcher generates a new secret for each launch. At startup the API mints one-hour tokens for the eight seeded subjects and keeps them in memory. The page keeps them out of the DOM and browser storage. See [`services/demo.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/demo.py).

</details>

<details>
<summary>Why do the numbers differ from the oracle</summary>

Each stack selects one price fixture. The ordinary stack uses prices-v1, which the [risk oracle](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/risk-fixture-oracle.md) covers. The demo launcher uses prices-demo-v2, which the [history oracle](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/_internal/frontend/evidence/independent-history-oracle.md) covers. Compare a screen with the oracle for its own fixture.

</details>

<details>
<summary>Why 404 for outsiders and 403 for a member</summary>

404 avoids revealing whether a hidden group exists. 403 says the caller belongs to this group but lacks the approver role for this action. See [`_authorize`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/services/proposals.py#L191).

</details>

<details>
<summary>What should an approver do with an old scenario</summary>

After `STALE_PORTFOLIO`, request a fresh scenario, review it, and commit with a fresh key. There is no automatic approval or queue. In the workspace that is **Analyze again**, then **Commit proposal**. See [ADR 0006](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/adr/0006-refresh-analysis-and-approval.md).

</details>

<details>
<summary>How were the risk numbers checked</summary>

An independent exact-fraction derivation supplies each oracle, and tests compare to 1e-12. There are 60 daily returns and sample variance divides by 59. The rolling volatility uses 20 returns and divides by 19. See the [risk oracle](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/risk-fixture-oracle.md).

</details>

<details>
<summary>What stops stack traces leaking</summary>

Debug defaults off and exception propagation is disabled. Error handlers return the generic contract envelope and log unexpected details only server-side. Framework statuses are folded into the contract catalog. See [`errors.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/routes/errors.py#L58), [`app.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/clearfolio/app.py#L23).

</details>

<details>
<summary>Does data survive restart</summary>

The named volume persists. Migrations are recorded under an advisory lock, and seeding preserves existing rows and refuses partial initialization. The standalone restart harness commits, restarts the database container, and compares state and replay. It is separate from pytest because it restarts containers. See [`run_restart.py`](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/scripts/run_restart.py).

</details>

<details>
<summary>How were coding tools supervised and corrected</summary>

The owner approved the plan, decisions, ADRs and tickets. Coding agents implemented tickets one at a time with tests and review. The journal records 55 fixed findings as corrections, including a key regex accepting a trailing newline (X-0002), a version-range test using the wrong integer width (X-0015) and Swagger contacting an external validator (X-0017). The owner found X-0016. See the [project journal](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/_internal/docs/project-journal.md).

</details>

<details>
<summary>What is next for Week 12</summary>

The worker and outbox, the separately deployed mock price provider, and a stability measure such as timeout/retry or a circuit breaker. The published scenario interaction is already in place, and the custom client shipped as the workspace. See [milestone brief](https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e/docs/milestone-brief.md).

</details>

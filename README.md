# Shared Paper Portfolio

**Company:** ClearFolio. **Product:** Shared Paper Portfolio, a decision workspace where a group manages a shared paper portfolio of fictional securities. Writers draft long-only BUY or SELL proposals and compare current and proposed holdings through a risk scenario; another Writer independently reviews a proposal revision, then the author applies an approved proposal against the analyzed portfolio version.

**Founder:** Andrew Pulsifer.

SOEN 387 final-phase service. The OpenAPI file `contracts/clearfolio-openapi.yaml` is the source of truth for every operation, schema and error code.

The [final HTTP contract candidate](docs/final-http-contract.md) specifies the
async and review design. Ownership, draft replay, milestone-record preservation,
async analysis, filtered lists, independent reviews, same-URL revisions and
author-only Apply are deployed. The served contract and live conformance describe
the current HTTP behavior.

## Stack

- Python 3.13, Flask, served by gunicorn (debug off)
- PostgreSQL 17
- Docker Compose (`db`, `api`, internal `price-provider` and `worker`)
- pytest with `jsonschema` contract validation

Code is layered: routes (HTTP only) → services (domain logic) → data layer (SQL). A route module never imports the database layer.

## Features

- Twelve group operations under `/groups/{g}` cover proposal creation and reads, revisions and revision history, portfolio and portfolio history reads, scenario requests and reads, independent review, Apply, and saved receipts
- Signed HS256 bearer tokens; shared group Write permission comes from the database
- Commit protected under concurrency: portfolio row lock, expected-version check, durable `Idempotency-Key` outcomes
- Owned drafts with optional exact-byte `Idempotency-Key` replay, scoped to the current member and group
- Group proposal collection with `author=me` and `awaiting=me` filters, and independent Writers' latest keyed reviews
- Populated milestone upgrades preserve proposals, saved scenarios, the ledger and old Apply outcomes; unknown authors remain `null`
- Durable QUEUED → RUNNING → READY/FAILED analysis, keyed capture intent and bounded compensation
- Provider-call timeout with bounded retry, full-jitter backoff and durable dead letters
- Historical mean return and sample volatility from versioned fixtures, for current and proposed holdings
- JSON errors contain `code` and `message` from a documented catalog. `STALE_PORTFOLIO` also includes `currentVersion`.
- `GET /health/live` (process) and `GET /health/ready` (database and migrations)
- Correlated JSON request, worker and provider events; `X-Request-ID` survives retries
- Swagger UI as the test front end
- The ClearFolio workspace: a plain HTML/CSS/JavaScript client in `frontend/`, served at `/` by the same service, with an isolated demo launcher

## Run the service

Requires Docker with Compose.

```sh
cp -n .env.example .env          # dev-only values; never overwrites an existing .env
docker compose down -v           # optional: start from a clean database
docker compose up -d --build --wait
curl -i http://127.0.0.1:8000/health/live
curl -i http://127.0.0.1:8000/health/ready
```

Quick-start links after startup:

- [Workspace](http://127.0.0.1:8000/) and [Swagger UI](http://127.0.0.1:8000/docs)
- [Liveness](http://127.0.0.1:8000/health/live), [readiness](http://127.0.0.1:8000/health/ready), and [served contract](http://127.0.0.1:8000/openapi.yaml)
- [Packaged two-Writer demo and sign-in setup](docs/workspace-demo.md), [HTTP contract](contracts/clearfolio-openapi.yaml), and [async analysis and recovery](docs/async-analysis.md)

The ordinary stack uses bearer tokens minted below; workspace passcode sign-in
is enabled only by the separate demo launcher described in the packaged guide.
Use the configured API port in these links if it differs from 8000. Build while
online. Port 5432 must be available for the default database binding. For a clean
grader rehearsal, use a new disposable `COMPOSE_PROJECT_NAME` for every Compose
command and inherited subprocess; inspect its volume names before `down -v`.

The API listens on `127.0.0.1:${API_PORT}` (8000 by default, never 5000, which macOS AirPlay holds). PostgreSQL is published on `127.0.0.1:${DB_PORT}` (5432). The API waits for database health (`pg_isready`); the worker waits for database and provider health before starting. API and worker apply migrations before serving or polling. Database data lives in the project-scoped named volume `<project>_clearfolio-postgres` and survives restarts; `docker compose down -v` deletes that project's volume.

`docker compose ps` shows health for all four services. API liveness stays local
to the process; readiness probes the database and migrations. Provider `/health`
is internal and unauthenticated. Worker health checks its database and a file
refreshed after each successful poll loop (`CLEARFOLIO_WORKER_HEARTBEAT`, default
`/tmp/clearfolio-worker-heartbeat`). A missing file, a loop stalled for 15 seconds,
or database loss fails the probe; Compose probes every 2 seconds. Provider failure
after startup does not affect API or worker health: calls use bounded retries.
Debug mode is off; the API and provider use gunicorn.

Successful (2xx) requests on API `/health/live`, `/health/ready`, and provider
`/health` are logged at DEBUG. Failed probes and other HTTP requests are logged
at INFO. Both Compose stacks default to `CLEARFOLIO_LOG_LEVEL=INFO`. Set it to
`DEBUG` when starting the services to include successful probes.

Follow an analysis with `docker compose logs --no-log-prefix api worker price-provider`.
Send a short opaque `X-Request-ID` (1–64 ASCII letters, digits or hyphens), or use
the generated ID in the admission response. The saved admission ID is restored
on every processing or compensation attempt and sent to the provider in
`X-Request-ID`. Filter JSON lines by `requestId` to join `http.request`,
`job.claimed`, `provider.call`, `job.ready`, `job.failed` and `job.dead_letter`.
Job events include `jobId`, `scenarioId`, `phase` and `attempt` (the next combined
processing/void count; rolled-back attempts can repeat a number). Provider calls
record the operation, HTTP status or `unavailable`, and duration in milliseconds.
Terminal events follow the database commit; a crash immediately after commit
can lose that log line, so persisted scenario/outbox state remains authoritative.
HTTP paths use route templates; unknown paths, queries, bodies, headers,
identities and exception details are omitted. Use opaque IDs without personal
information. Database failure before a claim produces `worker.database_unavailable`
without a job identity.

The token secret, issuer, audience and database URL come from the environment (`.env`). Compose refuses to start if any of them is missing. The values in `.env.example` are for local development only.

The [metered mock price provider](docs/price-provider.md) runs independently on
the Compose network at `http://price-provider:8001`, with no host port. Its
business calls share an environment-supplied data-plan credential; inspection
uses its own credential. Existing `.env` files need the `PRICE_PROVIDER_*` settings from
`.env.example`; missing credentials stop provider startup. It owns an in-memory
plan and fixture copy; its effects never touch the group ledger. A separately deployed worker calls it behind the service boundary; admission and reads never call the provider. See [async analysis](docs/async-analysis.md) for budgets, recovery and configuration.

`CLEARFOLIO_PRICE_FIXTURE` picks the packaged price fixture once at startup: `prices-v1` (the default, matching `docs/risk-fixture-oracle.md`) or `prices-demo-v2` (a reviewed synthetic path for the historical comparison, with the same final prices). Any other value stops startup with `Unsupported price fixture`. Every READY scenario records its `fixtureVersion` and saves its Current/Proposed `history` (growth index from 100 and 20-return rolling daily volatility); reading a scenario returns what was saved and never recalculates it.

Stop with `docker compose down`.

On first start, the API applies the seven ordered migrations (each in its own
transaction) and seeds the demo data atomically before serving. Migration 3
marks existing proposals and Apply outcomes as legacy without inventing identities.
Later starts preserve data; incomplete seed
state fails startup with a `Partial initialization` message instead of
overwriting data. Readiness returns 200 only while the database is reachable
and all seven migrations are recorded; otherwise it returns 503 `NOT_READY`.

New proposals record the authenticated subject as `author`. Drafting reserves
nothing. A supplied draft key replays the original 201 status and body for
identical bytes from the same current member, even after the proposal or
portfolio changes. Changed bytes, target or member return 409
`IDEMPOTENCY_KEY_REUSED`; missing optional keys create independent drafts.
Invalid input, denied access and infrastructure failures bind no key.

Legacy proposals and scenarios stay readable to current group members. New
analysis or Apply on an unknown-author draft returns 409
`PROPOSAL_AUTHOR_UNKNOWN`; a fresh Apply on a committed legacy proposal returns
`PROPOSAL_ALREADY_COMMITTED`. A current member supplying an old Apply key on a
visible legacy target gets generic `IDEMPOTENCY_KEY_REUSED`, including when the
proposal is committed. The old response and ledger are never changed or disclosed.
Only the recorded author, still a current group member, may Apply or replay an owned
proposal. Non-authors receive 403 before input parsing or replay, including approvers.
Apply locks the portfolio then proposal and checks commitment, proposal revision, outstanding change
requests, approval, expected version, scenario ownership, READY status, analyzed
version and fixture-price feasibility, in that order. Approval survives fresh analysis
for the same revision. Cash, holdings, version, proposal state,
one ledger transaction and the keyed receipt commit together. Exact authorized replay
returns the saved success or conflict without another trade. A delayed authorized
review replay also returns its saved verdict without changing current reviews.

In the workspace, open a legacy draft by ID and select **Copy to my draft**.
The page copies its saved side, security and quantity under the selected profile,
opens the new owned draft and leaves the old record and saved analyses intact.
Create and Copy each send a fresh draft key; the page never retries them
automatically. Direct API clients can replay a draft using the same key and bytes.

The Proposals page (`/proposals`) defaults to **My proposals** (drafts and
applied proposals); **Awaiting my review** selects the service's current queue.
Counts and empty states accompany each filter. **New proposal** opens the
creation form and **Cancel** returns to the selected queue. The lists use
`GET /groups/{g}/proposals?author=me` and `?awaiting=me`. **Refresh lists** reloads
both under the current tab's identity. Each entry shows saved terms, author,
state, latest analysis and review status. Each row links to
`/workspace/groups/{g}/proposals/{p}`; creation opens that detail URL too.
Direct entry, reload and browser Back/Forward reauthorize all protected reads.
Open an entry, then choose an older
READY result under **Saved analyses** if its newest analysis failed; the newest
failure remains visible beside the proposal. **Submit review** sends a keyed
`POST /groups/{g}/proposals/{p}/reviews`: APPROVE may omit a reason;
REQUEST_CHANGES requires 1–500 characters with a non-whitespace character.
An included approval reason has the same bounds. Only a current group Writer other
than the author may review, after any READY analysis. Each review replaces only
that reviewer's verdict. An earlier authorized keyed replay returns its saved
response without overwriting a later verdict. Refresh the proposal to see the
latest verdicts and reasons. Reviews attach to one immutable revision and survive
Portfolio-only analysis refreshes. Apply requires current-revision independent approval, no outstanding change
request and a fresh READY scenario; only the author may Apply or replay Apply.
Self-review and non-author Apply return 403. Invalid authentication returns 401;
cross-group requests, copied links and lost membership return group-scoped 404.
Current authorization is checked before recorded command replay. Unknown-author
records retain their restricted historical behavior. See ADR-0012.

Authors can edit DRAFT terms on the same workspace detail URL, or through Swagger
and curl. Read `GET /groups/{g}/proposals/{p}/revisions`
for `currentRevision`, the unchanged nested `proposal`, and revision histories
with terms, scenario links and verdicts. The author can POST complete terms plus
`expectedRevision` to that same endpoint, with an optional `Idempotency-Key`.
A substantive edit increments the revision; identical terms keep it. Earlier
terms and evidence remain readable after further edits and Apply.

After editing, include `expectedRevision` in scenario, review and Apply bodies.
Omission returns 409 `REVISION_REQUIRED`; an obsolete value returns 409
`STALE_REVISION`. Read the new terms and use a new key. Exact authorized retries
still return their saved outcome without changing the current revision or verdict.
Fresh analysis is explicit: only a READY result for the current revision opens
review, and Apply also requires the live Portfolio version. An outstanding change
request survives edits until its reviewer approves the current revision. Drain
older application instances before enabling edits. See
[ADR-0013](docs/adr/0013-proposal-revisions-and-review-history.md).

Demo token subjects (the `sub` claim) are:

| Group | Writer | Other Writers | Outsider (no membership) |
| --- | --- | --- | --- |
| 1 | `g1-member` | `g1-approver1`, `g1-approver2` | `g1-outsider` |
| 2 | `g2-member` | `g2-approver1`, `g2-approver2` | `g2-outsider` |

Group 1 starts with CAD100 and one A at version 0, matching
`docs/risk-fixture-oracle.md`. Group 2 starts with CAD100, no shares and
version 0. Neither outsider belongs to either group.

Migration 006 converts every existing drafting membership to `write`, preserving
subjects, membership keys, authorship and saved outcomes. New seeds use `write`;
the former database values `member` and `approver` remain equivalent Write aliases
for deployment compatibility. Usernames retain their original spelling. Drain
older application instances before enabling the new workflow (ADR-0012).

Mint development tokens using the API container's configured environment
(ordinary deployments have no login endpoint; the explicit loopback demo uses ADR-0011). Run one command for each seeded identity:

```sh
docker compose exec -T api python3 -m clearfolio.auth g1-member
docker compose exec -T api python3 -m clearfolio.auth g1-approver1
docker compose exec -T api python3 -m clearfolio.auth g1-approver2
docker compose exec -T api python3 -m clearfolio.auth g1-outsider
docker compose exec -T api python3 -m clearfolio.auth g2-member
docker compose exec -T api python3 -m clearfolio.auth g2-approver1
docker compose exec -T api python3 -m clearfolio.auth g2-approver2
docker compose exec -T api python3 -m clearfolio.auth g2-outsider
```

Each command prints one HS256 token valid for one hour. Send it as
`Authorization: Bearer <token>` to `GET /groups/1/portfolio` (or group 2).
This CLI is for local development only: anyone holding the secret can mint
identities. The app refuses a missing secret or one shorter than 32 UTF-8
bytes. Issuer and audience must also be configured. Current database
membership grants access, so outsiders get 404 even with a valid token.

## Swagger UI

Open <http://127.0.0.1:8000/docs> (use your `API_PORT` if it differs). The
page loads the contract from `/openapi.yaml`, which is the file
`contracts/clearfolio-openapi.yaml` served byte for byte. Swagger UI 5.29.0
(Apache-2.0, licence in `clearfolio/static/swagger-ui/LICENSE`, bundled
third-party notices in `swagger-ui-bundle.js.LICENSE.txt`) is bundled in the
repo, so the page makes no request to an outside host and works offline. The
contract's server URL is `/`, so **Execute** calls the same origin that served
the page, whatever `API_PORT` is. The token is kept only in page memory, never
in browser storage: after a reload, authorize again.

To call a protected operation:

1. Mint a token as shown above, for example `docker compose exec -T api python3 -m clearfolio.auth g1-member`.
2. Click **Authorize**, paste the token into the `bearerAuth` value box (without the `Bearer ` prefix) and click **Authorize**, then **Close**.
3. Use **Try it out** on an operation, such as `GET /groups/{g}/portfolio` with `g` = 1.

## Demo workspace

For the final two-Writer revision rehearsal from an extracted submission,
follow [Packaged workspace demo](docs/workspace-demo.md), including offline
preparation, same-URL revision, independent approval and refreshed Portfolio.

On the demo-launcher stack, sign in with a seeded username and configured passcode. The workspace opens
on that account's Portfolio (cash in CAD, holdings and version) and shows the
identity and group beside Sign out. Use separate browser profiles for the
author and reviewer. The workspace also supports proposals, analysis,
reviews, Apply, request details and the API docs.

Use the **Portfolio** (`/portfolio`) and **Proposals** navigation links to move
between pages. Proposal detail starts with saved terms, author and the next
action, then Scenario analysis (Current/Proposed table and saved historical
charts), Reviews and Apply. The Growth index and Rolling volatility share a
date inspector: use arrow keys, Home/End or click either chart. Legacy READY
analyses without history retain their summary and provenance with an explicit
chart-unavailable message. Draft and ID lookup controls remain below the detail
for creating or opening another proposal.

Portfolio shows **Historical analysis** between cash/version and Holdings, using
the same Growth index, Rolling volatility, keyboard/pointer date inspector and
data table with one Portfolio series. `GET /groups/{g}/portfolio/history` returns
one authorized snapshot (cash, shares and version) with its fixture provenance
and calculated history. Refresh and successful Apply replace that whole view
together; an obsolete response cannot restore an earlier version. The read is
local and read-only, with no scenario, provider charge or ledger effect.

This illustrates the current allocation over the server's configured synthetic
fixture, including cash with zero return. Weights use final-date values including
cash and remain fixed: hypothetical daily rebalancing of fractional positions,
without costs. Growth compounds these returns from an index of 100. Rolling
volatility is sample standard deviation over 20 trailing daily returns
(denominator 19), in daily decimals, not annualized. The first 20 price dates
are unavailable; later true zero values remain zero. Synthetic dates include
weekends. This is neither recorded ledger performance nor a forecast. Saved
proposal history continues to describe its original scenario, even after Apply.
A zero-cash, empty Portfolio still displays its snapshot with analysis explicitly
unavailable because allocation weights are undefined; it has no fabricated chart.
See [the allocation-history decision](docs/adr/0015-current-allocation-history.md)
and [the independent fixture oracle](docs/risk-fixture-oracle.md).

On detail, **Edit proposal** opens the form for the author to revise side, security and quantity.
**Revision history** retains every revision's terms, verdicts, reasons and saved
scenario links. Historical results are labelled and cannot enable Apply for changed
terms. After an edit, explicitly **Analyze proposal**; another Writer finds the
READY revision in **Awaiting my review**, then approves or requests changes with
a reason. A requesting reviewer must approve the current revision to clear their
request. The Apply blocker names missing analysis, approval, requests or a stale
Portfolio. Refreshing only the Portfolio keeps the revision's approval; analyze
again at the fresh version. Every command includes the viewed revision. A stale
revision response refreshes current terms without resending the rejected action.
**Apply trade** asks for confirmation of the terms, revision, scenario and
Portfolio version before sending one keyed Apply. Its receipt and provenance
stay readable after reload and for another group Writer through
`GET /groups/{g}/proposals/{p}/receipt`, which returns the saved outcome and the
scenario used by Apply. An unavailable historical outcome is explained instead
of reconstructing it from live holdings. See ADR-0014.
**Retry/replay last commit** explicitly retrieves that tab's saved
outcome using the frozen body and key. The service rechecks current authorization.

### Frontend and backend

| Directory | Holds | Never holds |
| --- | --- | --- |
| `frontend/` | The workspace page (`index.html`), its stylesheet, its script and the folio mark. Plain files, no build step, served from the same origin. | SQL, the signing secret, token minting, financial calculations or permission rules |
| `clearfolio/` | HTTP routes, services, domain and risk calculations, persistence, and demo credential checking and sessions (`clearfolio/services/demo.py`) | Workspace markup or application JavaScript |

`clearfolio/routes/workspace.py` only sends the public frontend shell at the
workspace routes, serves `/frontend/...`, and translates the demo session endpoints. The page calls the
documented operations; the service decides every 401, 403 and 404.

### Launch

Online, once (builds the demo image from this checkout and pulls
`postgres:17` if missing; the browser for tests is installed separately, see
below):

```sh
python3 scripts/demo.py --prepare
```

Before launching, supply `CLEARFOLIO_DEMO_PASSCODES` in the launcher environment
as a JSON object mapping seeded usernames (for example `g1-member` and
`g1-approver1`) to private passcodes. Set it using your environment manager
or a hidden prompt; do not put the values in source, shell history, URLs or
logs. At least one seeded account must be configured; unknown account names
fail startup. The launcher generates independent random bearer-signing and
session-signing secrets per launch. It never prints credentials.

Then, offline, for every rehearsal:

```sh
python3 scripts/demo.py               # start or resume, then open the browser
python3 scripts/demo.py --no-open     # same, print the address only
python3 scripts/demo.py --fresh       # reset the demo's data to the seed first
python3 scripts/demo.py --api-port 9387 --db-port 56387
```

The launcher never rebuilds or downloads during a normal launch. It runs
the separate Compose project `clearfolio-demo` from `compose.demo.yaml`, with
its own volume, on `127.0.0.1:8387` (API) and `127.0.0.1:55387` (database) by
default. A normal launch keeps the demo's data; `--fresh` deletes only that
project's containers and volume. Neither touches the ordinary `compose.yaml`
project or reads or rewrites `.env`. The demo always uses the
`prices-demo-v2` fixture. The launcher reads the API's published port from
Compose, waits for `/health/ready`, and opens the page only when the demo
`/demo/info` reports this launch's id, so another healthy service on that port
is never opened. A port already in use is reported as a conflict.

### Demo sign-in and sessions

Demo mode is on only in the loopback demo project
(`CLEARFOLIO_DEMO_MODE=1`). Ordinary startup returns 404 for
`/demo/session`, `/demo/bootstrap` and `/demo/info`; Swagger and curl
continue using the development CLI and ordinary bearer authorization.

`POST /demo/session` checks the configured username and passcode and sets a
host-only HttpOnly, SameSite=Strict cookie scoped to `/demo`. Invalid
credentials return the standard 401 error without identifying which value
was wrong. The no-store bootstrap now returns only the authenticated
account's identity, group, role label, expiry and bearer. Passcodes are
cleared after submission; bearers live only in page memory. Browser
persistent storage holds neither. The demo API refuses non-loopback Host
names and foreign Origin headers. Compose publishes its port on 127.0.0.1.

Sign in as `g1-member` in one browser profile and `g1-approver1` in another.
Both land on Group 1 Portfolio with CAD 100.00, A 1 and version 0 on a fresh
seed. A bad passcode shows a recoverable error. Sign out in the author profile:
its workspace closes and stays signed out on reload; the reviewer remains
signed in. Sign in again to continue. Sessions expire after one hour and
return to sign-in; no launcher restart is needed. A relaunch rotates both
signing secrets, invalidates old sessions and bearers, and keeps demo data.

The **Request group** control in **Demo tools** supports cross-group denial demonstrations while
the signed-in identity and home group remain visible. It cannot change
identity. Role labels grant no permission: every domain call, including
recorded command replay, still verifies the bearer and reads current
database authorization. Sign-out deletes this profile's cookie and discards
its page token; an already issued bearer remains valid until expiry, as with
ordinary bearer clients. See [ADR-0011](docs/adr/0011-demo-sign-in-and-session-isolation.md)
for the local exception to the no-login rule.

## Run the tests

```sh
python3 -m pip install -r requirements-test.txt
python3 -m pip install pytest-playwright
python3 -m playwright install chromium
docker compose up -d --wait db
python3 -m pytest
```

`requirements-test.txt` adds the pinned OpenAPI validator and browser-test stack (pytest-playwright
0.10.0, Playwright 1.65.2, greenlet 3.5.6) to `requirements.txt`, so the
`pip install pytest-playwright` line is then already satisfied at the tested
version. `playwright install chromium` downloads the Chromium build that
Playwright 1.65.2 pins (Chrome for Testing 159.0.8154.6, about 300 MB, online
once). The service image still installs only `requirements.txt`.

Browser tests carry the strict `browser` marker. Run them alone with
`python3 -m pytest -m browser --browser chromium`; plain `python3 -m pytest`
runs them too. They are never skipped: a missing package, a missing Chromium or
an unusable browser fails the run. Each one drives real Swagger UI or
workspace controls in headless Chromium against the service in a separate
local process and a disposable database, then checks the response against the
contract and the database with SQL. The launcher case
(`tests/test_demo_launcher.py`) needs Docker: it builds the demo image from the
checkout, runs `scripts/demo.py` against a disposable `clearfolio-demo-test-*`
project on free ports, and removes that project and its volume afterwards.
`docs/control-inventory.md` lists every control and the
test that executes it. Keep pytest-playwright's `--tracing`, `--video` and
`--screenshot` options off: those captures would contain the bearer token, so
the tests fail if they are turned on.

Copy `.env.example` to `.env` for Compose as above. Tests set their own
test-only environment values and use disposable databases in the running
Compose PostgreSQL instance. For a different database host port, set
`CLEARFOLIO_TEST_DATABASE_URL` to a PostgreSQL URL on that port (separate
from the API's container database URL). Tests that prove a definition-of-done
item carry a marker `dod1` to `dod10`, so one item can be run alone, for example
`python3 -m pytest -m dod8`. Markers are strict: an unregistered marker is an error.

## Check the live contract

With the Compose database running and host dependencies installed, run:

```sh
python3 tests/run_conformance.py
```

This Chapter 2 conformance harness starts the production service in a separate
live process on an ephemeral localhost port, using a disposable database that
is migrated, seeded and dropped automatically. It talks to the service over
HTTP only and validates every checked response body against OpenAPI with
`jsonschema`, reusing the course listing's `schema_for` pattern. The header
prints the command, revision (including a dirty-tree indicator), and versions;
each check prints PASS or FAIL. The command exits nonzero for a failed check
or any declared operation/status pair left untested, including future entries.

The explicit `NAMED_EXEMPTIONS` list in `tests/conformance.py` reports each
group operation's 500 `INTERNAL_ERROR` and 503 `SERVICE_UNAVAILABLE`, plus
readiness's 503 `NOT_READY`, as "covered in-process by #3, #6, #7 and #15".
These failures cannot be induced in a healthy live service; no fault-injection
route or deployment flag is added. All other pairs, including commit's 422
for references outside PostgreSQL's stored integer ranges, are exercised live.

The same command runs under `python3 -m pytest` with marker `dod5`, together
with a unit check that new contract entries are reported as untested.
`CLEARFOLIO_TEST_DATABASE_URL` selects another database host/port as above;
the harness never loads `.env` or changes the demo database.

## Reproduce the concurrency cases

With the Compose database running and host dependencies installed, run:

```sh
python3 tests/run_races.py
```

This Chapter 7 harness runs the unsafe lost-update control and three protected
races through real Flask routes in a separate, threaded HTTP server on an
ephemeral localhost port. Each case creates and later drops its own disposable
`clearfolio_test_*` database in the Compose PostgreSQL instance.
The demo database is read only to compare its rows before and after the run;
its data is never reset. `CLEARFOLIO_TEST_DATABASE_URL` selects a different
host/port in the same way as pytest. No `.env` values are loaded by the harness.

Two authors concurrently Apply independently approved BUY 8 C proposals with READY
scenarios at version 0, against CAD100 and no shares. A test-only persistence
adapter waits at a bounded barrier after all reads and checks, before writes,
then saves stale absolute values without the lock/version protocol. It is
injected directly through the app factory; production configuration cannot
select it. Database constraints remain enabled.

The unsafe control succeeds only for two 201s, two CAD80 ledger trades,
displayed CAD20, eight C at version 1, and ledger-implied cash of -CAD60.
A missing barrier peer raises an explicit timeout error and fails the run.

The protected cases use the production adapter: two proposals and different
keys produce 201 plus 409 `STALE_PORTFOLIO`; one proposal and two keys produce
201 plus 409 `PROPOSAL_ALREADY_COMMITTED`; the same author's raw body and key produce
two identical 201s. Every protected case ends with CAD20, eight C, version 1
and one ledger trade, with balances reconciling to the ledger. The command
prints every response and final state, and fails if any expectation fails.
These checks also run under `python3 -m pytest` (protected `dod1`, unsafe `dod2`),
including the single-request timeout and unchanged demo rows. See
`docs/concurrency-evidence.md` for the course basis and accepted outcomes.

## Check the definition of done

With Docker running and host dependencies installed, run:

```sh
python3 scripts/check_dod.py
```

(`scripts/check_dod.sh` is a one-line wrapper for the same command.) It copies
`.env.example` to `.env` if `.env` is absent, runs `docker compose down -v`
and `docker compose up -d --build --wait`, waits for `/health/ready`, then runs
the ten definition-of-done checks in order through `python3 -m pytest -m dodN` and the
standalone harnesses (`tests/run_conformance.py`, `scripts/run_restart.py`).
It prints PASS or FAIL per check, a summary table and the verified commit SHA,
exits non-zero if any check fails, and leaves the stack up and healthy. It is
not collected by `python3 -m pytest`. To replace a check's command, pass
`--override N=command`; with `--no-compose` the Compose start is skipped.

## Check restart durability

For worker-only recovery after capture and from committed compensation, run the
separate [Compose worker crash proof](docs/worker-recovery.md). It creates and stops its
own disposable project and records provider uptime across the worker restart.

With the full Compose stack running and host dependencies installed, run:

```sh
python3 scripts/run_restart.py
```

This standalone DoD 7 command (the restart check for #20) drafts a BUY 8 C
proposal, requests a READY scenario and commits it through the live HTTP
launcher on a disposable database. It stops that server, restarts only the
Compose `db` container, waits for database health and starts a new server on
the same database. It prints and compares before/after portfolio cash,
holdings and version, the committed proposal, the stored commit response
read through idempotent replay, and the complete ledger row (read with SQL
because the contract has no ledger GET). A mismatch exits nonzero.

The database is dropped even on a failed comparison. The demo database is
read only to verify unchanged rows; the Compose API is never restarted.
The command verifies its `/health/ready` returns 200 and leaves Compose up
and healthy. `CLEARFOLIO_TEST_DATABASE_URL` selects the database host/port
as above. Default `python3 -m pytest` exercises harness failure handling
without restarting containers; the actual restart runs only with the command
above, separately from pytest. The course basis is Chapter 6 durability,
Chapter 7 transactions and the restart run of Assignment 2 (its own
`run_restart.py`, not part of this repository).

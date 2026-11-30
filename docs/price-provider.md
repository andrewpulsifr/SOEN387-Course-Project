# Internal metered price provider

This independent Flask process owns a copy of the synthetic CAD fixture and an
in-memory data plan. It has no connection to PostgreSQL or the group ledger.
The [separate analysis worker](async-analysis.md) calls it through an adapter;
API requests never do. ADR-0008 describes the hold, capture and compensation
decision.

## HTTP examples (defined before handlers)

All POST bodies are JSON objects. Business calls require `X-Api-Key` containing
`PRICE_PROVIDER_API_KEY`. Missing or invalid credentials return
`401 {"error":"UNAUTHORIZED"}` before any effect or replay.

| Request | Example response |
| --- | --- |
| `GET /health` | `200 {"status":"ok"}` (no credential) |
| `POST /snapshots`, `Idempotency-Key: scenario-1`, body `{}` | `200 {"snapshotKey":"scenario-1","status":"HELD","expiresAt":"2026-12-01T12:05:00+00:00","fixture":{"version":"prices-v1","currency":"CAD","securities":{"A":[{"date":"2025-01-01","priceCad":"100.00"}]}}}` |
| `POST /captures`, `Idempotency-Key: capture-1`, body `{"snapshotKey":"scenario-1"}` | `200 {"snapshotKey":"scenario-1","status":"CAPTURED"}` |
| `POST /voids`, `Idempotency-Key: void-1`, body `{"snapshotKey":"scenario-1"}` | `200 {"snapshotKey":"scenario-1","status":"VOIDED"}` |
| `GET /holds/scenario-1`, `X-Inspection-Key: <inspection credential>` | `200 {"snapshotKey":"scenario-1","captureKey":"capture-1","status":"CAPTURED","chargeCount":1,"providerInstance":"<process id>","captureOutcome":{"snapshotKey":"scenario-1","status":"CAPTURED"}}` |

The snapshot example abbreviates the fixture: normal snapshots contain every
security and all 61 dated closes, identical to the selected packaged version.
Keys use the operation prefix and the same positive scenario id. Capture and
void must identify the matching snapshot key. Unsupported JSON or keys return
400 `INVALID_REQUEST`. Unknown capture/inspection returns 404 `NOT_FOUND`.

Each new snapshot reserves one plan unit. Exhaustion returns
402 `PLAN_EXHAUSTED`. Replays return the original body and status, even after a
hold transitions. Simultaneous duplicates have one effect. Capture consumes the
reserved unit once. Void first releases it; capture then returns 409
`HOLD_VOIDED`. At or after expiry, capture returns 409 `HOLD_EXPIRED`. Expiry is
checked under the transition lock on calls, including quota checks, without a
sweep. Capture first makes void report `CAPTURED`, never a refund. A void of an
unknown hold returns `ABSENT`. Inspection reports the effective live hold state,
the stored `capture-{id}` outcome (or null), and `chargeCount` (0 or 1) in this
provider process. Replayed captures count once. It computes expiry without
changing state, consuming controls, capturing or voiding. Only the inspection
credential reads this evidence; it grants no business or control authority.
The lookup is also the worker crash proof's committed-capture check.

A missing hold returns HTTP 404 with `error: NOT_FOUND`, `status: MISSING`
and the same evidence fields. `providerInstance` changes on process restart.
Missing evidence and a zero count in a new process never prove an earlier
capture did not occur. Only a live VOIDED or EXPIRED hold confirms uncharged;
HELD and MISSING remain unknown. Invalid inspection keys return HTTP 400.

Holds, keyed outcomes and controls are lost on provider restart. This mock must
run as **one process with threads**, so concurrent calls share the same lock and
store. A restart can erase evidence of a charge; a new scenario can draw again.
Worker recovery must keep the provider running; provider durability is outside
this mock.

## Configuration and startup

Compose builds a separate `price-provider` service from `Dockerfile.provider`,
listening on port 8001 on the Compose network, with no host port. It does not
depend on the API or database. `GET /health` is the internal health check.

Set `PRICE_PROVIDER_API_KEY` and `PRICE_PROVIDER_INSPECTION_KEY` in the
environment. They must be nonempty and distinct. `PRICE_PROVIDER_PLAN_UNITS`
defaults to 100; `PRICE_PROVIDER_HOLD_SECONDS` to 300;
`PRICE_PROVIDER_FIXTURE` to `prices-v1` (also supports `prices-demo-v2`). These
are startup settings; invalid settings stop startup. Local development examples
are in `.env.example`.

Run `docker compose up -d --build --wait price-provider`. For local HTTP work,
run `gunicorn --bind 127.0.0.1:8001 --workers 1 --threads 8
'price_provider.app:create_app()'` with those environment values set.

## Credentialed fault controls

Controls default off. Set `PRICE_PROVIDER_CONTROL_ENABLED=1` and a nonempty
`PRICE_PROVIDER_CONTROL_KEY`, distinct from both other credentials, to enable
`POST /_control`. Send `X-Control-Key`, never the data-plan credential.
Disabled returns 404; unauthorized returns 401. No rejected request arms a
control or consumes an existing one.

Example: `POST /_control`, `X-Control-Key: <control credential>`, JSON
`{"mode":"503","times":2,"operation":"capture","key":"capture-1"}`
returns `200 {"armed":true}`. It arms the next two matching capture calls;
unrelated calls continue normally. Controls are queued in arrival order; the
first matching control consumes one count per valid, authenticated business
call, including replay calls. Health and inspection never consume controls.

| Mode | Effect |
| --- | --- |
| `503` | Return `503 {"error":"UNAVAILABLE"}` before any effect; no stored outcome |
| `timeout` | Commit the normal effect and delay the response (default 3 seconds, longer than the default 2-second worker timeout) |
| `delay` | Commit the normal effect, then delay the response by the supplied `delay` seconds |
| `misaligned` | A new snapshot holds normally and returns HTTP 200 with an interior dated price removed from one security |
| `malformed` | A new snapshot holds normally and returns HTTP 200 with `fixture.securities` missing |

`times` is a required integer from 1 to 1000. Optional `operation` is
`snapshot`, `capture` or `void`. Optional `key` uses that operation's prefix;
if both scopes are present they must agree. Data faults match snapshots only.
Optional `delay` is a finite number greater than zero and at most 30 seconds,
allowed only for `delay` (required) and `timeout` (optional). Set a client
timeout below it to observe a lost reply. Unknown fields, invalid scopes,
wrong types or bounds return 400 `INVALID_REQUEST` without altering controls.
Corrupt snapshots are saved as the keyed response and replay identically;
arming a data fault never rewrites an earlier snapshot. Delays happen outside
the state lock, so capture and void can race while a response is outstanding.

## Record an operator finding

Use the existing `CAPTURE_UNRESOLVED` dead letter's `scenarioId` (available in
the `job.dead_letter` log event or `outbox.dead_letter`). Build the API image
with `docker compose build api` after updating the checkout. Supply the dedicated
`PRICE_PROVIDER_INSPECTION_KEY` through your shell environment for the one-off
command; do not put it in a command argument, report or log. Neither the ordinary
API container nor the worker receives this key. The one-off API image supplies
the operator code, database configuration and internal Compose network.

Read evidence only, also suitable for establishing capture before a worker crash
(replace `42` with the scenario ID):

```sh
docker compose run --rm --no-deps -e PRICE_PROVIDER_INSPECTION_KEY api python3 -m clearfolio.operator inspect 42
```

Append the live evidence and its computed disposition to PostgreSQL:

```sh
docker compose run --rm --no-deps -e PRICE_PROVIDER_INSPECTION_KEY api python3 -m clearfolio.operator record 42 --operator demo-operator --follow-up "Escalate to provider support; retain prior charge evidence"
```

| Live evidence | Recorded disposition |
| --- | --- |
| CAPTURED, committed keyed capture, charge count 1 | `CONFIRMED_CAPTURED` |
| VOIDED or EXPIRED, charge count 0 | `CONFIRMED_UNCHARGED` |
| HELD or MISSING (including after provider restart) | `UNKNOWN`; `--follow-up` required |

Authentication failures, unavailable lookup and malformed evidence fail the
command without a finding; retry inspection after restoring access. They never
stand for uncharged. An unknown finding sets `followUpRequired: true` and stores
the human's next action. An identified operator is an audit label supplied by
the trusted local operator, not an authenticated member identity.

The command prints the committed finding as JSON. It includes `scenarioId`, the
originating `requestId`, `operator`, PostgreSQL `recordedAt`, `disposition`, live
`evidence`, `followUpRequired` and `followUp`. A transaction appends it to
`outbox.dead_letter.operatorFindings` and sets `operatorFinding` to the latest
entry; concurrent operators keep both entries. Original code, reason and attempt
counts remain intact. Repeated commands append new observations. Findings are
durable in PostgreSQL even when provider memory is lost.

Read back the complete dead letter without changing it:

```sh
docker compose exec -T db psql -U clearfolio -d clearfolio -c "SELECT dead_letter FROM outbox WHERE scenario_id = 42;"
```

No operator lookup or recording repairs, captures, voids, requeues or publishes
READY. The scenario stays FAILED with its original support message and no
automatic retry. Follow up unknown charges with the provider; a fresh scenario
has a fresh key and can incur a distinct charge while this one remains unresolved.
The count describes only the current provider process: after its restart, a
missing hold and count zero are unknown even if an earlier finding confirmed a
capture. Earlier findings remain in PostgreSQL for that follow-up.

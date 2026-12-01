# Asynchronous scenario analysis

Admission checks feasibility against the API's immutable fixture, then commits
the request-time inputs, QUEUED scenario and unique `analyze` outbox row together.
An optional group-scoped `Idempotency-Key` binds exact bytes, method, path and
authenticated member. Current membership is checked before replay. Matching
retries return the saved 202, correlation ID and Location even after the proposal
commits; a changed request or another member's key returns 409. No provider call
or risk calculation runs on the request path.

Admission locks Portfolio then proposal, checks the expected proposal revision,
and stores that revision and its terms with the worker inputs (ADR-0013). Revision
1 still permits the legacy empty body; after editing, send `expectedRevision`.
The scenario's revision association also covers pre-upgrade inputs without
rewriting them. A late older-revision job stays historical and cannot open review
or Apply for current terms. Charging, capture and compensation remain unchanged.

Run `docker compose up -d --build --wait` with the provider credentials from
`.env.example`. Compose starts the API, PostgreSQL, provider and separate
`python3 -m clearfolio.worker` process. Existing READY history is preserved.
Poll the returned URL until READY or FAILED; the workspace polls automatically.
QUEUED, RUNNING and FAILED retain the request-time metadata with null comparison
views and no history. A new scenario never changes portfolio assets or ledger.

The worker takes a READ COMMITTED `FOR UPDATE SKIP LOCKED` claim for one
attempt, then commits RUNNING using another connection. HTTP holds only the
outbox lock, never a proposal or portfolio lock. A dead attempt session abandons
processing. Crashed transactions roll back their increments; committed attempts
share a budget of three across snapshot and capture. No lock is held while
waiting for a persisted `next_attempt_at`.

| Worker environment | Default | Meaning |
| --- | --- | --- |
| `CLEARFOLIO_PROVIDER_URL` | Compose: `http://price-provider:8001` | Internal provider origin |
| `PRICE_PROVIDER_API_KEY` | Required | Business-call credential |
| `CLEARFOLIO_PROVIDER_TIMEOUT` | 2 seconds | Timeout per provider call |
| `CLEARFOLIO_WORKER_IDLE_TIMEOUT` | 10 seconds | PostgreSQL idle transaction limit; at least three calls plus 4 seconds |
| `CLEARFOLIO_RETRY_BASE` | 0.5 seconds | First full-jitter ceiling |
| `CLEARFOLIO_RETRY_FACTOR` | 2 | Exponential multiplier |
| `CLEARFOLIO_RETRY_CAP` | 4 seconds | Maximum jitter ceiling |
| `CLEARFOLIO_WORKER_HEARTBEAT` | `/tmp/clearfolio-worker-heartbeat` | Container-local loop progress file; stale at 15 seconds; health also probes the database |

Timeouts, refused connections and 500/502/503/504 are transient. Other provider
rejections and invalid data end processing. Wire validation parses decimal CAD
prices and ISO dates; pure validation then requires each current/proposed
security to have the saved 61 strictly increasing, unique dates and valuation
price. Matching count and end date alone are insufficient. Missing or wrong
interior dates are never repaired. Calculation uses saved cash and holdings,
60 daily decimal observations, fixed valuation-date weights, sample volatility,
and paired growth/rolling history as documented in the
[fixture oracle](risk-fixture-oracle.md). No fees, forecast, annualization or
actual daily whole-share rebalancing is implied.

Before capture, a short second transaction locks the proposal `FOR SHARE` and
rechecks DRAFT. It commits an immutable timestamp and computed result in
`scenarios.capture_intent`; failure to commit prevents capture. Recovery reuses
`capture-{scenarioId}` and this exact result, even after later commitment. An
expired uncaptured hold fails with durable reason `HOLD_EXPIRED`.

Processing failure first commits the compensation phase, original reason and
counts. Reclaim then performs void only under `void-{scenarioId}` (naming
`scenario-{scenarioId}`), for at most three additional committed attempts.
Captured publishes the saved intent as READY. Voided, expired or absent publishes
FAILED with the original reason. Terminal scenario and outbox changes commit
together, and terminal states never change. Exhausted void writes a durable
`outbox.dead_letter` with both counts, original reason, scenario/request IDs and
ERROR `job.dead_letter` and `job.failed` events: `CAPTURE_UNRESOLVED` with intent or `VOID_UNRESOLVED`
without. Member responses omit provider and billing internals. Unresolved capture
shows `ANALYSIS_REQUIRES_SUPPORT` with no retry action; an operator uses the
[provider inspection procedure](price-provider.md) and records the finding on
the dead letter. A separate scenario can incur a second charge.

Limitations: provider state is in memory. Worker-only recovery assumes that
provider holds and keyed results remain available; simultaneous provider restart
is outside that guarantee. Crash rollbacks do not consume budgets, so repeated
crashes can exceed three network sends. Expiry ends this loop only for uncaptured
holds. Completion time includes queue wait and polling and is not a deadline.
The Apply slice proves final Apply versus intent ordering; the standalone worker
crash proof covers process restarts. These boundaries follow
[ADR-0009](adr/0009-outbox-worker-and-capture-reconciliation.md).

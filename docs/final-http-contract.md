# Final HTTP contract candidate

[The final candidate](../contracts/clearfolio-final-candidate.yaml) specifies the
final phase before its handlers land. It is OpenAPI 3.1, version
`2.0.0-candidate`. [The milestone contract](../contracts/clearfolio-openapi.yaml)
remains served at `/openapi.yaml` and used by Swagger UI and live conformance.
The candidate is a standalone document so reviewers and client tooling can load
it without modifying the running service's contract. Its examples are illustrative
wire representations, not claims that the final handlers already exist.

Issue #33 promotes ownership and preserved historical reads, optional keyed
draft creation, and legacy command guards into the served contract and live
checks. Issue #35 promotes
keyed async analysis, four-state polling and optional failure details into the
served contract. Issue #36 adds metric units and executable consumer compatibility
checks. Issue #37 promotes the filtered collection, keyed reviews and latest verdicts. Review reasons are
optional for APPROVE and required for REQUEST_CHANGES; an included reason is
1–500 characters with a non-whitespace character. Issue #38 promotes author-only
Apply and replay, approval/change-request gates, portfolio-then-proposal locking,
and atomic receipts into the served contract, with live race reconciliation.

Issue #49 adds the revision contract to the **served** OpenAPI document. The
candidate remains the earlier final-phase review artifact, not the workspace
revision specification. ADR-0013 supersedes immutable proposal terms and
proposal-wide approval; use the served contract for all new revision clients.

Run `python3 -m pytest tests/test_final_contract.py` to validate both documents as
OpenAPI and validate every candidate request, response and response-header example
against its schema. The negative examples check review validation, null views,
history restrictions and optional additions. Run `python3 tests/run_conformance.py`
for the deployed HTTP boundary and `python3 -m pytest` for the full suite with real
PostgreSQL. Install the pinned validator with `requirements-test.txt`.

The approach follows contract-first and live conformance from Chapter 2, §2.8,
PDF pp18–19. Separating the candidate during staged implementation is an
engineering extension: it lets the existing HTTP checks keep exposing deployed
drift. <!-- CR-01, CR-03; issue #32 -->

All request and response bodies below use `application/json`. Apply keeps the
existing route name `commit`; the UI label does not rename the operation.

| Operation | Success body | Success status |
| --- | --- | --- |
| `POST /groups/{g}/proposals` | `Proposal`, including `author`, `reviews`, `reviewStatus` | 201 |
| `GET /groups/{g}/proposals` | `{proposals: [ProposalSummary, ...]}` | 200 |
| `GET /groups/{g}/proposals/{p}` | `Proposal` | 200 |
| `GET /groups/{g}/proposals/{p}/revisions` | `{proposal, currentRevision, revisions}` | 200 |
| `GET /groups/{g}/proposals/{p}/receipt` | `{receipt, scenarioId}` (original CommitResult and applied scenario) | 200 |
| `POST /groups/{g}/proposals/{p}/revisions` | `{proposalId, revision, side, securityId, quantity}` | 200 |
| `POST /groups/{g}/proposals/{p}/scenarios` | `{scenarioId, statusUrl}`, `Location: statusUrl` | 202 |
| `GET /groups/{g}/scenarios/{s}` | `Scenario` in any of four states | 200 |
| `POST /groups/{g}/proposals/{p}/reviews` | `{proposalId, reviewer, verdict, reason}` | 200 |
| `POST /groups/{g}/proposals/{p}/commit` | Existing `CommitResult` receipt | 201 |

`GET /groups/{g}/portfolio/history` adds a dedicated authenticated read for the
Portfolio page. Its `PortfolioAnalysis` contains the unchanged Portfolio shape
under `snapshot`, plus fixture provenance and one server-calculated history
series. All values use that snapshot's cash, holdings and version. It is a local
read. A zero-cash empty snapshot returns `history: null` with
`unavailableReason: ZERO_PORTFOLIO_VALUE` because its weights are undefined;
the Portfolio summary remains readable. Positive-value snapshots require the
dated series and omit that reason. This read has
no scenario admission, provider charge or ledger effect; unauthorized
and hidden groups retain 401 and 404, with the usual 500/503 infrastructure errors.
The history method and limits are specified in
[ADR-0015](adr/0015-current-allocation-history.md).

Existing Portfolio and health operations retain their representations. Each operation's
OpenAPI responses pin its full status/code set; no 405, 413 or 415 is introduced.
Errors stay `{code, message}`, with `currentVersion` required only on
`STALE_PORTFOLIO`. The top-level `Error.code` remains a closed enum, extended with
`PROPOSAL_AUTHOR_UNKNOWN`, `CHANGES_REQUESTED` and `APPROVAL_REQUIRED`.
The served revision contract also adds `REVISION_REQUIRED` and `STALE_REVISION`.

`author` and `reviewer` are authenticated subject strings. Legacy proposals have
`author: null`; new proposals always have an author. Detail has one latest review
per reviewer, ordered by reviewer. `reviewStatus` is `CHANGES_REQUESTED` if any
latest review requests changes across revisions, otherwise `APPROVED` if any
latest verdict approves the current revision, otherwise
`UNREVIEWED`. It does not add proposal states: those stay DRAFT and COMMITTED.
Collection summaries include terms, state, draftVersion, author, latestScenario
and reviewStatus. Detail also includes scenarios and reviews. Latest scenario is
the newest timestamp with ID tie-break, or null; an older READY for the current
revision remains available for review.

The collection is ordered by proposal ID ascending. `author=me` and `awaiting=me`
intersect; together they return an empty array because self-review is forbidden.
Awaiting means an authored DRAFT with any current-revision READY scenario, a current group Writer other
than the author, and no latest APPROVE for that revision by that caller. A newer FAILED does not
remove an older READY from eligibility. Unknown/repeated query parameters and
values other than `me` return 400 after visibility checks.

Review accepts `{"verdict":"APPROVE"}` or
`{"verdict":"REQUEST_CHANGES","reason":"Please refresh the analysis."}`.
A change request needs a supplied reason of 1–500 characters including a
non-whitespace character. The bound counts the supplied string without trimming.
APPROVE may omit reason (response `reason: null`); an included reason has the same
bounds. Missing, blank, oversized or incorrectly typed reasons return 400.
Each reviewer replaces only their own latest verdict and retains the old verdict
in history. Approval survives new analysis and Portfolio changes for the same
revision, so it can cover numbers the reviewer did not see. An edit requires new
analysis and approval. Outstanding requests cross edits until the same reviewer
approves the current revision.

The author POSTs `{expectedRevision, side, securityId, quantity}` to `/revisions`.
Complete identical terms keep the revision; changed terms increment it. GET on
that path exposes revisions ascending, with scenario summaries newest first and
review history in recording order, in one consistent database snapshot. Scenario
links return their original saved result, including valid legacy results without
history. The original `draftVersion` never changes. No revision metadata is added
to closed legacy response schemas or previously saved command outcomes.

`expectedRevision` is optional on scenario, review and Apply requests only while
the proposal is unedited revision 1. After an edit, a fresh omitted revision is
409 `REVISION_REQUIRED`; a different explicit revision is 409 `STALE_REVISION`.
Both use `{code, message}`. After current authorization and validation, exact keyed
replay precedes commitment, author-known and revision gates. For fresh commands,
those three gates precede the existing READY/review/Portfolio checks. A scenario
from another revision returns `SCENARIO_MISMATCH` at Apply's scenario-match gate.
Edits/reviews lock proposal; admission/Apply lock Portfolio then proposal. Inputs
snapshot the revision and terms; late work stays historical with the existing
provider/recovery semantics. Drain older instances before enabling edits.

The candidate's `info.description` pins the full command precedence from
ADR-0007 and ADR-0010:

1. Authenticate before target/key lookup (401), then check current membership and
   target visibility (404).
2. On the original visible legacy group/method/Apply target, a current member's
   syntactically valid legacy key and valid request return generic 409
   `IDEMPOTENCY_KEY_REUSED`, including changed valid bodies and already committed
   legacy targets. Return no saved response, change no key and execute no trade.
   This exception never grants access across groups or targets.
3. Fresh commands on legacy drafts return 409 `PROPOSAL_AUTHOR_UNKNOWN` before
   author/reviewer eligibility; fresh commands on legacy committed proposals
   return `PROPOSAL_ALREADY_COMMITTED`. Copy immutable terms into a new draft.
4. For authored proposals, check current permission before parsing or replay:
   non-author Apply is 403; review by the author is 403. ADR-0012 grants shared
   Write to all formerly drafting members; current membership precedes replay.
   Any current member may request analysis on an eligible authored DRAFT.
5. Validate request/key before binding, then replay an authorized exact command
   before evaluating mutable business state. Input failures never bind keys.
6. Fresh review checks commitment, then any READY scenario. Fresh Apply checks
   commitment, outstanding changes, approval, expected portfolio version,
   scenario match, READY, scenario version and feasibility, in that order.

Apply locks portfolio then proposal; review locks only proposal. A change request
accepted first produces `CHANGES_REQUESTED` on Apply even when analysis is stale.
Apply accepted first produces `PROPOSAL_ALREADY_COMMITTED` on a fresh review.
An authorized delayed keyed review returns its original outcome after either a
newer verdict or Apply, without replacing the latest verdict or altering the ledger.

Keys are unique within a group for the database lifetime and bound to the member,
method, concrete path and exact body bytes; credentials are excluded. Whitespace
changes, changed paths and cross-member reuse return 409 after current permission
checks. Another group has an independent namespace. Apply requires a valid key;
draft, revision, analysis and review accept optional keys. Missing optional keys mean fresh
commands, while malformed supplied keys are 400. An absent analysis body and `{}`
are different byte sequences. Concurrent identical keyed commands serialize to
one effect and replay the same result. Save authorized successes and business 409s
atomically; 400/401/403/404/422 and infrastructure failures bind no key.
Each POST's `x-keyed-replay` example gives concrete request bytes and identical
first/retry outcomes. Analysis replays its original 202 body **and Location**, even
after the scenario becomes terminal. A repaired command uses a fresh key.

Every polling example includes request-time portfolio version, valuation date,
date range, fixture/calculation versions, observation count and units. QUEUED,
RUNNING and FAILED have null `current`/`proposed` and omit `history`. READY keeps
the existing values and optional saved history, including valid historical results
without history. The first poll may be any state; stop on READY or FAILED.

Optional FAILED `failure` has `code`, `message`, `recommendedAction`. Known pairs:

| Code | Action |
| --- | --- |
| `PROVIDER_UNAVAILABLE` | `REQUEST_NEW_SCENARIO` |
| `PRICES_TEMPORARILY_UNAVAILABLE` | `REQUEST_LATER` (no waiting period promised) |
| `PRICE_DATA_INVALID` | `NONE` |
| `PROPOSAL_ALREADY_COMMITTED` | `NONE` |
| `ANALYSIS_REQUIRES_SUPPORT` | `NONE` |

Both strings are open. If either is unknown, show the message and offer no action;
missing details mean generic failure. FAILED is terminal regardless of details.
A new-scenario action uses a fresh key and normal authorization/feasibility checks.
Provider status codes, holds, plans and dead letters remain internal.

Optional `PortfolioView.metricUnits` supplies `{unit, period}` for `totalValueCad`,
`cashCad`, `cashWeight`, `meanDailyReturn` and `volatility`. CAD values and weights
are at `valuation-date`; returns and volatility are `decimal`/`daily`. Existing
money strings and numeric values stay intact. Consumers fall back to legacy
labels/formatters for omitted or unknown metadata.
The workspace derives labels independently for Current and Proposed and lists
all five metrics' units in provenance. It retains the existing money, decimal
and percentage formatters under the accepted E′ fallback; metadata-driven
format selection is deferred. Stored historical results are never backfilled.

Compatibility is narrow: an old consumer must tolerate additional properties to
read responses containing `failure` or `metricUnits`; a new consumer must handle
their omission. The milestone strict response schemas reject these additions.
Its closed error enum rejects the new business codes. Live conformance now polls the actual service to a terminal state rather than assuming the first poll is READY.
Author-only Apply/replay replaces the milestone's approver-only rule, and legacy
drafts become read-only. These are explicit release boundaries, not additive
compatibility claims. Actual two-generation consumer behavior belongs with the
consumer implementation; offline example validation does not prove it.

The executable consumer checks use a recorded milestone reader that selects its
required fields and tolerates additions, and the actual workspace in Chromium.
Real-provider reconciliation responses exercise every public failure mapping,
including expired holds and both exhausted-compensation outcomes. The workspace
checks absent details, independently unknown codes/actions, plain-text messages,
terminal polling, and a fresh-key new request after authorization or cash changes.
These consumer records complement the separate live HTTP conformance poll.
Metric checks read actual HTTP responses with an old reader, then open saved
responses in the workspace with known, omitted, unknown and mixed metadata.
Both new fields are absent in the older response shapes; values and rounding
remain unchanged.

Promote each implemented behavior's schemas, examples, status/code declarations
and live HTTP checks together into the served contract. Extend the live matrix
for collection/review, all four scenario states, current authorization and keyed
replay before removing the corresponding candidate material. Keep the live
coverage check's missing-operation/status failures; do not exempt unimplemented
candidate operations to make deployed coverage appear complete.

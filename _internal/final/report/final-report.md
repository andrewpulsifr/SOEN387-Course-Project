# ClearFolio

### Shared Paper Portfolio | Final project report

Andrew Pulsifer | SOEN 387 | November 30, 2026 | Solo project

Implementation examined: a597eed055c0b47131e46adb43e853f6ada13b4e. This report accompanies that service version; the report-only commit adds supporting material. Repository: https://github.com/andrewpulsifr/SOEN387-Course-Project. Commit and journal identifiers below identify real retained evidence; illustrative JSON is labelled separately from observations.

## 1. Overview

ClearFolio is the fictional company behind Shared Paper Portfolio, a group decision workspace for a portfolio of fictional securities. Its purpose is to let members compare a proposed long-only BUY or SELL with current holdings before spending shared paper cash. It makes no real investment, brokerage or payment to a member's account. The company, rather than the portfolio, pays the mock market-data plan's usage cost.

The main client is the same-origin HTML/CSS/JavaScript workspace. Members draft and analyze trades; independent approvers review immutable terms; the author applies an approved, current analysis and receives a receipt. Swagger UI is a second client for inspecting the contract and making authenticated requests. Python HTTP clients exercise the same interface for conformance, races and crash proofs. A separate worker is the client of the mock price provider. This is a solo project, so no pairs-only contribution statement is included.

## 2. Contract and interface

The served OpenAPI 3.1 document, contracts/clearfolio-openapi.yaml, defines eight group operations. GET reads the portfolio, a filtered proposal collection, a proposal detail or a saved scenario. POST creates a draft, requests analysis, records a review or applies a trade. Apply's HTTP path ends in /commit although the workspace calls it Apply. Health reads are public. /openapi.yaml and /docs expose the contract and bundled Swagger UI.

Illustrative exchange (g=1, p=1, s=1; IDs are examples):

```text
POST /groups/1/proposals
{"side":"BUY","securityId":"B","quantity":1}
-> 201 Proposal: saved terms, author, state, scenarios, reviews
POST /groups/1/proposals/1/scenarios  body: {}
-> 202 {"scenarioId":1,"statusUrl":"/groups/1/scenarios/1"}
Location: /groups/1/scenarios/1
```

Poll that URL with GET: 200 contains QUEUED, RUNNING, READY or FAILED. Every state preserves request-time version, dates, fixture/calculation provenance and units. Non-READY views are null; READY includes Current/Proposed comparison values and may include saved history. POST reviews accepts {"verdict":"APPROVE"}; REQUEST_CHANGES requires a bounded nonblank reason. Author Apply sends {"scenarioId":1,"expectedVersion":0} with an Idempotency-Key; its 201 receipt includes transactionId, proposalId, portfolioVersion, cashCad and holdings.

Errors have {code,message}; only STALE_PORTFOLIO additionally requires currentVersion. Examples are 401 UNAUTHORIZED, hidden-resource 404 NOT_FOUND, 403 FORBIDDEN, 409 APPROVAL_REQUIRED or STALE_PORTFOLIO, 422 INVALID_TRADE, and controlled 500/503 failures. Messages never disclose stack traces. Schema, error and replay rules are executable, rather than inferred from HTTP status alone. Course basis: TAUGHT, Chapter 2, section 2.8, contract conformance.

<!-- pagebreak -->

### Contract evolution and compatibility boundaries

The compatible additions are optional FAILED.failure {code,message,recommendedAction} and READY comparison metricUnits {unit,period} per metric. Existing money strings and numerical values are preserved. A recorded milestone reader selects its required fields from actual HTTP responses and tolerates added fields. The current workspace consumes those same responses in Chromium. Tests cover known, omitted, independently unknown and mixed metadata; legacy labels and existing formatting remain the fallback. Unknown failure vocabulary displays plain text with no action. Polling stops on terminal status even when failure is absent.

VERIFIED: tests/test_consumer_compatibility.py and tests/test_metric_compatibility.py exercise both generations. This is a bounded compatibility claim. Strict milestone schemas with additionalProperties:false reject the additions; the milestone's closed top-level Error.code enum also rejects the new business codes. Async timing invalidates a client that assumes its first poll is READY. Author-only Apply/replay replaces approver-only Apply. Legacy drafts are readable but cannot be freshly analyzed or applied; matching old Apply keys return generic IDEMPOTENCY_KEY_REUSED without disclosing a saved outcome. Those are explicit release boundaries, not additive compatibility. TAUGHT: Chapter 3, section 3.7 qualifies compatibility by schema policy; INTERP: Chapter 10, section 10.3 qualifies it by consumer dependencies.

## 3. Architecture

```text
 Browser workspace / Swagger UI / Python HTTP clients
                         | HTTP + bearer token
 +-----------------------v-------------------------+
 | API process: Flask routes (HTTP translation)     |
 |     -> services + pure domain/risk rules         |
 |     -> SQL data adapters                        |
 +-----------------------|-------------------------+
                         v
 PostgreSQL: portfolios, proposals, scenarios, reviews,
             ledger, keyed outcomes, outbox
                         ^
                         | claim + commit one attempt
 +-----------------------|-------------------------+
 | Separate worker -> analysis service/domain      |
 |                 -> price HTTP adapter           |
 +-----------------------|-------------------------+
                         | foreign HTTP boundary
                         v
 Separate mock price provider: fixture + in-memory
 plan, holds, keyed effects; isolated control/inspection
```

Routes authenticate and translate HTTP; services decide visibility, authority and business rules; data adapters perform SQL within the chosen transaction. Route modules never import the database layer. Pure risk functions can be checked without HTTP or PostgreSQL. The price adapter validates wire shape; domain validation checks alignment. The worker uses this service boundary, not the public API's request path, for foreign calls. Admission, polling and Apply never wait on the provider.

The provider is independently deployed with its own process, store and fixture copy. It has no host port in Compose. PostgreSQL is the authority for local work and receipts; provider memory is the authority for that running provider's effects. A local transaction cannot roll back a remote capture. ADR-0008/0009 define reconciliation across this boundary. ENG: holding only an outbox-row lock during a bounded call preserves exclusive attempts without blocking cash or proposal rows; the lock is released before backoff.

<!-- pagebreak -->

## 4. Data model and concurrency

Five ordered, recorded migrations run before serving, each transactionally: 001 creates groups, users, memberships, portfolios, holdings, proposals and ledger; 002 adds saved scenarios, scenario-linked ledger references and durable idempotency outcomes; 003 preserves old rows as legacy and introduces authenticated authors/key owners; 004 adds capture intent, failures, replay headers and the outbox; 005 adds latest proposal reviews. Securities live in packaged fixtures, not a securities table. Existing READY results and ledger history survive upgrade; missing authors are never invented. A partial seed fails startup rather than overwriting data.

Money uses integer cents in storage and decimal strings on the wire; quantities are positive whole shares. Foreign keys keep scenarios with their group/proposal. Holdings are keyed by portfolio/security. One ledger row per proposal is a database backstop. Reviews are keyed by proposal/reviewer. UNIQUE(kind,scenario_id) gives one analysis event; UNIQUE(group_id,idempotency_key) serializes keyed commands. JSONB stores immutable scenario inputs/results, capture intent and failure/dead-letter evidence. Status/result constraints prohibit results on a non-READY scenario.

The contended resource is a group's shared cash and holdings. Two CAD80 buys can both read CAD100 and overwrite each other's absolute balance if validation and writes are not serialized. A nonnegative cash CHECK alone misses this lost update. Apply uses READ COMMITTED and pessimistically locks the portfolio FOR UPDATE, then the proposal FOR UPDATE. After waiting it reads the current version and rechecks gates. This single resource row is a simple serialization point for a small shared portfolio; optimistic retry would repeat work under contention. expectedVersion also detects analysis made obsolete between transactions. TAUGHT: Chapter 7, sections 7.1.3-7.1.4; the choice and additional proposal lock are ENG (ADR-0003/0007).

Fresh Apply checks commitment, outstanding change requests, approval, expected version, scenario ownership, READY status, analyzed version and feasibility, in that order. Current authorization precedes exact keyed replay; replay precedes mutable business checks. Cash, holdings, version, proposal state, ledger and saved keyed outcome commit atomically. Deadlock SQLSTATE 40P01 retries the whole transaction at most three times; exhaustion leaves the key unbound.

VERIFIED on November 30 with python3 tests/run_races.py: from CAD100, no C shares and version 0, two independently approved BUY 8 C trades at CAD10 produce one 201 and one 409 STALE_PORTFOLIO/currentVersion=1. Final state is CAD20, eight C, version 1, one ledger row and two saved outcomes. Same proposal/different keys produces 201 plus PROPOSAL_ALREADY_COMMITTED. Identical concurrent key/bytes produces two identical 201 receipts, one transaction and one saved outcome. Each reconciles holdings/cash to the opening state plus ledger.

The isolated unsafe adapter instead returns two 201s: displayed cash CAD20 and eight C, but two ledger rows imply negative CAD60 and sixteen C. Only test persistence is unsafe; the demo seed stays unchanged. This observed disagreement proves why a nonnegative balance is insufficient. Real PostgreSQL wait-edge tests also establish both review/Apply and capture-intent/Apply orders. Reviews lock only the proposal; capture intent takes its FOR SHARE lock. Whichever commits first controls the subsequent state check. Evidence: commit 91d0c43, docs/concurrency-evidence.md, tests/test_apply_locking.py.

<!-- pagebreak -->

## 5. Foreign integration and failure handling

Analysis admission checks feasibility using the API's immutable local valuation fixture, then atomically commits QUEUED, saved inputs and one outbox event before returning 202. The separate worker claims due work FOR UPDATE SKIP LOCKED, holding the outbox lock for one attempt. A separate short transaction publishes RUNNING for display. A worker crash rolls back its attempt and releases the claim, while RUNNING can remain visible until reclaim. TAUGHT: Chapter 9, section 9.2 supplies the atomic outbox principle. EXT: ADR-0009 adds display state, exclusive attempts and capture reconciliation.

The provider's snapshot places a usage hold under scenario-{scenarioId}; capture-{scenarioId} and void-{scenarioId} name its terminal operations. Stable keys replay stored effects in that provider process. Before any capture send, another short transaction rechecks DRAFT under the proposal share lock and commits immutable capture intent with the computed result. If this commit fails, no capture is sent. Recovery with intent resumes the same capture and stored result, rather than recalculating from possibly lost prices. Every final scenario write is conditional, guarding against a stale worker.

There are three committed processing attempts shared by snapshot and capture, then up to three committed compensation attempts. Defaults: 2-second call timeout; full-jitter exponential backoff with 0.5-second base, factor 2, 4-second cap. Scheduling commits next_attempt_at and releases the lock during waiting. Connection failures, timeouts and 500/502/503/504 are transient; 402, other 4xx, malformed data and date misalignment end normal processing. The worker commits compensation phase, original reason and counts before its first void. Reclaim of that phase sends only void, even with processing budget left. INTERP: Chapter 9, sections 9.3-9.4 motivates keyed retry and a new forward action to reverse a hold; the budgets and hold protocol are ENG extensions, not a claimed course implementation.

Void returning captured publishes READY from saved intent. Voided, expired or absent ends FAILED with the original reason. Failure never changes the portfolio ledger. An unconfirmed void exhausts into a durable dead letter: CAPTURE_UNRESOLVED when intent exists, otherwise VOID_UNRESOLVED. The former shows ANALYSIS_REQUIRES_SUPPORT with no automatic retry action. Other public failures include PROVIDER_UNAVAILABLE/REQUEST_NEW_SCENARIO and PRICE_DATA_INVALID/NONE. Internal billing and provider reasons stay out of member responses.

VERIFIED worker-only SIGKILL proofs at commits 644b2d2/a597eed: capture moves RUNNING/zero results/pending to READY/one result/done, returning the exact saved intent and retaining one provider charge. Compensation retains INVALID_PROVIDER_DATA, processing count 1 and void count 1 across the kill; replacement calls only void 503 then 200, ending FAILED, counts 1/3, zero results and zero charges. Assets/ledger stay identical. Recorded elapsed capture checkpoints were 11.754/13.750 seconds and compensation 12.875/15.372 seconds, including build/startup. The provider process remains the same (docs/worker-recovery.md; journal D-0174).

Operators inspect with separate authority and record CONFIRMED_CAPTURED, CONFIRMED_UNCHARGED or UNKNOWN evidence on the dead letter. In the #40 live proof, provider restart destroys earlier evidence: a new observation becomes UNKNOWN while retaining the earlier confirmed finding. A follow-up explanation is mandatory for unknown disposition. Recording does not repair/retry the job or erase counts. Evidence: 97d260f, journal D-0170/D-0172; INTERP, Chapter 9, section 9.6, human handoff after automation stops.

<!-- pagebreak -->

## 6. Security self-review

The public HTTP boundary accepts untrusted tokens, paths, query parameters, JSON, keys and request IDs. HS256 signature, fixed algorithm, issuer, audience, expiry and subject are checked before protected lookup. Current database membership determines visibility; a valid token from another group still gets hidden-resource 404. A token establishes identity rather than granting every operation. The local development minting CLI is not a production login system; anyone holding the signing secret can mint identities.

Services enforce record-level authorization before body parsing or saved-response replay. Only the current author can Apply an owned proposal; an approver other than that author can review after a READY result. At least one approval and no outstanding request for changes are required. Membership removal revokes reads and replay even for the original caller. A keyed receipt never serves as an authorization capability. TAUGHT: Chapter 8, sections 8.1 and 8.5 separates authentication from authorization; the author/reviewer workflow is an ENG extension in ADR-0007.

Broken object-level authorization example: a valid g2-approver1 token submits Apply for g2-member's proposal. The service returns 403 FORBIDDEN before replay or input parsing and changes no cash, holdings, ledger or keys. The test includes malformed input and an existing receipt key; another-group caller gets 404. The current author, after independent approval, can obtain/replay 201. VERIFIED: tests/test_apply.py, tests/test_hostile_input.py and the live conformance 403 case; retained in 91d0c43. Guessing an ID or acquiring a reviewer role cannot confer author authority.

Input validation bounds quantities, enumerated trade sides, identifiers, review reasons and full-string keys; extra/incorrectly typed JSON is refused. SQL uses parameters. Client-supplied subjects never replace the verified identity. The browser renders provider/member messages as text. Access-loss handling clears protected views and raw request details and rejects late responses from an invalidated access generation.

The worker/provider boundary uses an environment-supplied data-plan credential, without forwarding a member's bearer token. Provider wire data is untrusted until shape and exact saved-date/valuation checks pass. Fault controls are off by default and require an independent control key when enabled. Read-only hold inspection uses a third credential; plan/control keys cannot inspect, and inspection cannot mutate or arm faults. The ordinary API has none of these provider credentials. Provider health is internal and public only on its private network.

The operator CLI is a trusted local database tool, not a member endpoint. Operator names are audit labels, not separately authenticated accounts. Logs allowlist safe event fields and opaque correlation IDs, excluding tokens, credentials, bodies, identity and exception text. Request IDs persist through admission, worker retry and provider call; durable state remains authoritative if a crash loses a post-commit log line. Health distinguishes process liveness from database/migration readiness; worker heartbeat additionally detects a stalled loop. VERIFIED: #39's isolated checks retained 30 correlated events and #40 tested credential isolation. Limits include development secrets, no TLS gateway, no public identity onboarding and a volatile single-process provider. These are deployment work before exposure beyond the local course environment.

Report-time verification of the unchanged service: python3 -m pytest passed all 983 tests, zero skipped, in 299.90 seconds against real PostgreSQL, Chromium and disposable Compose checks. Live conformance exercised 39 operation/status pairs, with 17 named infrastructure exemptions and zero untested. Three protected races and the unsafe control passed. Historical crash/operator observations are identified separately on page 4.

<!-- pagebreak -->

## 7. AI collaboration log

These four actual corrections are traceable to issue prompts, journal records and commits. Prompt excerpts quote retained ticket instructions, not reconstructed chat. The journal attributes discovery to review-agent, including self-review; it does not establish that the founder personally discovered each defect. "Founder correction" below identifies the corrective implementation retained in the founder's repository and its rationale. Assistance was treated as a hypothesis to check against the contract, tests and course principles (CP-24).

### A. A schema allowed impossible scenario results

Prompt (#2): "JSON Schemas for every request and response" with "the scenario status enum QUEUED, RUNNING, READY, FAILED". Produced: an if-READY schema requiring results, without the corresponding else restriction. A FAILED, QUEUED or RUNNING response could still contain results and validate. Founder correction: require null Current/Proposed outside READY and add negative validation cases. Rationale: a valid representation must distinguish an unfinished result from a completed one; a happy-path schema is insufficient. Evidence: X-0001, commit 1b7f80a, tests/test_contract.py; TAUGHT, Chapter 2, section 2.8. The current schema additionally restricts history to READY.

### B. A regex looked anchored but admitted a newline

Prompt (#2): "fixed format: 1-128 characters of [A-Za-z0-9_-]" with the prescribed schema pattern. Produced: ^[A-Za-z0-9_-]{1,128}$ as if it alone guaranteed a full-string match. Under the validator's search semantics, $ can match before a final newline. Founder correction: document the full-string rule while retaining the fixed schema pattern (1b7f80a); current runtime validation uses re.fullmatch. Rationale: replay keys need a complete-input rule rather than prefix acceptance. Evidence: X-0002, D-0031, clearfolio/validation.py. A direct validation check for this report rejects a trailing newline and accepts the ordinary key; the historical correction did not add that regression test. This is ENG boundary validation, not a claim that the course teaches this Python regex edge case.

### C. Revocation cleared a view but left protected JSON

Prompt (#37): "clear protected content when authentication or visibility is lost". Produced: list-denial handling cleared principal views but left an earlier protected response in Request details; a late 200 could refill it. Founder correction: clear those details on denial and reject invalidated successful reads before recording them. Rationale: access revocation covers every displayed copy, including diagnostics and asynchronous results. Chromium removes membership without switching profiles and releases an earlier real 200 after the denial. Evidence: X-0068, commit 79d3f414, tests/test_browser_reviews.py. X-0068 explicitly corrects X-0067's erroneous fix pointer. Course relationship: INTERP, Chapter 8, section 8.5, service ownership; browser generation guards are ENG.

### D. Authorization changes made hostile-input tests misleading

Prompt (#38): "Apply on an owned proposal is forbidden for all non-authors including approvers and takes precedence over payload/key parsing or replay". Produced: inherited hostile-payload regressions still sent Apply as an approver who was not the author, so they received 403 before exercising input validation. Founder correction: send hostile payloads as the actual author for validation checks while retaining independent non-author denial tests. Rationale: a green test can prove the wrong seam after authority changes; access control and parsing each need observable evidence. Evidence: X-0075, commit 91d0c43, tests/test_hostile_input.py and tests/test_apply.py. This preserves the contract's deliberate authorization precedence rather than moving parsing ahead of permission to satisfy an old test.

<!-- pagebreak -->

## 8. Limitations and future work

The method uses 61 aligned synthetic daily CAD closes, 60 simple returns, fixed valuation-date weights, zero-return cash, arithmetic mean and sample volatility (59 denominator). Growth starts at 100; rolling volatility uses 20 returns. Outputs are daily decimals, not annualized forecasts. Whole-share long-only trades exclude fees, interest, dividends, shorts and leverage. Fixed weights do not simulate daily whole-share rebalancing. For one A plus CAD100 versus buying one B, the independent rational oracle gives Current mean 1/440, volatility 0.0481300416630992; Proposed mean 1/198, volatility 0.00509312610191526. Tests require finite values within 1e-12 (docs/risk-fixture-oracle.md; tests/test_risk.py). Perfect anticorrelation demonstrates covariance, not predictive skill (CP-35).

Approvals attach to immutable terms and survive reanalysis and portfolio changes: the approver may not have reviewed the applied numbers. Version checks protect execution freshness; future scenario-bound approval would protect reviewer freshness. Unknown-author legacy drafts need copying. Metadata-derived labels retain existing formatters; format selection is deferred.

Provider restart loses holds, keys and charge evidence; missing evidence cannot exonerate an earlier capture. A distinct scenario may incur another charge while the earlier case remains unresolved. Crash rollbacks exclude attempts from budgets, so repeated crashes can delay completion indefinitely. Future work: durable provider storage, operator authentication and billing reconciliation; queue-age alerts and a circuit breaker; public identity/TLS deployment; scenario-bound approval if required.

## 9. Run and verification instructions

Use the accompanying revision, Docker Compose, Python 3.13 and PostgreSQL 17. In a fresh checkout, --env-file selects development settings; shell overrides take precedence. Ports 8000/5432 must be free. Use an unused project name; preserve other stacks/volumes. Replace secrets before non-demo deployment. Start all four services without editing .env:

```text
docker compose --env-file .env.example -p clearfolio-report up -d --build --wait
docker compose --env-file .env.example -p clearfolio-report ps
curl -i http://127.0.0.1:8000/health/live
curl -i http://127.0.0.1:8000/health/ready
docker compose --env-file .env.example -p clearfolio-report exec -T api \
  python3 -m clearfolio.auth g1-member
```

Open /docs and authorize with the token (no Bearer prefix). Draft BUY 1 B, request analysis, poll to terminal, review as g1-approver1 (same minting CLI), then Apply as g1-member with expectedVersion=0 and a fresh key. The workspace at / needs automatic demo profiles: python3 scripts/demo.py --prepare, then python3 scripts/demo.py --no-open launches its isolated demo. Ordinary mode has no bootstrap. Stop while preserving data: docker compose --env-file .env.example -p clearfolio-report down (no -v).

For verification, run python3 -m pip install -r requirements-test.txt and python3 -m playwright install chromium, then python3 -m pytest from the repository root against PostgreSQL on 5432; the test role needs CREATEDB. For another port set CLEARFOLIO_TEST_DATABASE_URL. Tests never read .env. Run python3 tests/run_conformance.py and python3 tests/run_races.py. Worker crash proofs are separate: python3 scripts/run_worker_recovery.py capture --run-dir /tmp/cf-capture-new and the same command with compensation and a different new directory. They build disposable projects with .env.example and ephemeral ports, stop them afterward, and retain volumes. Run python3 scripts/run_restart.py separately; it restarts the selected Compose database, so finish pytest first. The #41 recorded database restart proof passed; crash results are on page 4. The owner submits the separate PDF by December 3, 2026, 11:55 p.m. Toronto time; this report performs no submission or release tagging.

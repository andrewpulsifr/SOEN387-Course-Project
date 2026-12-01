# Individual defense walkthrough (#43)

The instructor chooses the code and change (CP-23, CR-48, outline §6.3 p5,
REQ). This is a prepared, verified example for practice, not a prediction or
claim that the founder has already completed the oral defense. The demo reserves
7:00–10:00 for individual explanation and editing. Ask to use this example only
if consistent with the instructor's request.

## Explain the existing implementation

Use the symbol names below to navigate; they stay useful as line numbers change.
For each, explain the input, authorization, transaction boundary, failure and test.

| Code / test | Explanation to give in your own words |
| --- | --- |
| `clearfolio/routes/proposals.py`, `clearfolio/validation.py`; `tests/test_layering.py` | Routes translate HTTP and validate against OpenAPI. Services enforce membership, author and review rules. Data modules issue parameterized SQL. A route never imports the database. |
| `ProposalService.request_scenario`, `_admit_scenario`; `tests/test_async_admission.py` | Current membership and feasibility first; lock portfolio for a coherent cash/holdings/version read. Save request-time inputs, QUEUED and outbox in one transaction. Return 202; no foreign HTTP on this path. |
| `AnalysisRepository.claim`, `AnalysisWorker.run_once`; `tests/test_analysis_worker.py` | READ COMMITTED plus SKIP LOCKED claims one outbox row per attempt. Another connection publishes RUNNING. No portfolio lock over provider HTTP. Retry scheduling commits and releases the lock; a crash rolls the attempt back. |
| `AnalysisWorker._process`, `AnalysisRepository.save_intent`; `tests/test_capture_recovery.py` | Validate dates/prices and compute before capture. Commit immutable result intent after a shared proposal lock checks DRAFT. Saved intent and stable capture key bridge a lost reply or worker death. READY and outbox done commit together. |
| `AnalysisWorker._compensate`; `tests/test_compensation.py` | Three committed processing attempts, then up to three void attempts. Compensation phase/reason/counts persist; reclaim only voids. Confirmed capture publishes saved intent; confirmed void/expiry/absence fails; unresolved outcome retains dead letter and requires support. |
| `ProposalService._authorize_review`, `_authorize_commit`, `_commit_trade`; `tests/test_reviews.py`, `tests/test_apply.py`, `tests/test_write_permission.py` | Any current group Writer may independently review another Writer; only the author applies (ADR-0012). Self-review and non-author Apply are 403 witnesses. Current membership is checked before input and saved replay. Outstanding changes outrank approval, then expected version/scenario checks run under the portfolio lock. Ledger, assets, state and outcome commit atomically. |
| `ProposalSession.lock_portfolio`, `tests/test_apply_locking.py`; live shared-cash race | CAD100 cannot fund two CAD80 trades. One row lock serializes Apply. Both arrive with v0: one commits v1, the other returns STALE_PORTFOLIO; reanalysis plus a new key is deliberate recovery. |
| `run_command` in `clearfolio/services/keyed_commands.py`; `tests/test_idempotency.py` | Same group key binds member, method, path and exact body bytes. Saved successes and business conflicts replay. Authorization is fresh; changed bytes/path/member cannot take the old result. |
| `clearfolio/auth.py`, `clearfolio/integrations/prices.py`; `tests/test_auth.py` | Verified member JWT is never forwarded to provider. Worker has its own environment credential. Provider data, inspection and control credentials grant different operations. Logs retain correlation IDs and omit bearer tokens. |

Course alignment reuses read rows whose source hashes were verified unchanged:
TAUGHT CR-01/03 support contract-first conformance, TAUGHT CR-17 supports the
portfolio row lock, INTERP CR-22/26 supports service authorization, and INTERP
CR-52 supports stable keys on retry. EXT CR-50 applies atomic outbox intent to
QUEUED admission. The implementation descriptions above are VERIFIED by the
named tests and live checks; review workflow, budget numbers and capture intent
are ENG/EXT choices in ADR-0007/0009. Provider-process memory and unbounded crash
rollbacks limit the guarantee: one worker interruption with a surviving provider
is not global exactly-once billing.

## Prepared small change: identify the liveness service

Add optional `service: "clearfolio"` to `GET /health/live` while keeping
`status: "live"`. It is local response metadata: liveness must stay cheap and
independent of PostgreSQL or the provider. The current checkout intentionally
still returns only `status`; the edit below has been verified in an external copy.

1. Copy `_internal/final/demo/defense_test.py` to
   `tests/test_defense_service.py` when beginning the actual defense change.
   Run `python3 -m pytest tests/test_defense_service.py -q`: one assertion should
   fail because the new field is absent. Explain why that is a behavioral failure.
2. Contract first: in `contracts/clearfolio-openapi.yaml`, under only
   `/health/live` → GET → 200 → schema → properties, add
   `service: { const: clearfolio }`. Keep `required: [status]`.
3. In `clearfolio/routes/health.py`, change only the `live()` response:

   ```python
   return jsonify({"status": "live", "service": "clearfolio"}), 200
   ```

4. Run the focused command from the repo root:

   ```sh
   python3 -m pytest tests/test_defense_service.py tests/test_app_skeleton.py tests/test_contract.py tests/test_readiness.py -q
   ```

The new test makes a real Flask request, forbids a dependency probe, validates
the new response and the old status-only shape against the new schema, and
rejects an unexpected service value. The existing readiness tests use real
PostgreSQL to check migrations and unavailable-database behavior.

Compatibility explanation: adding the property to the new schema permits the
new response despite `additionalProperties: false`. Optional means a new client
can still read an old status-only response. A client validating against the
**old closed schema** could reject the extra field; do not claim universal
backward compatibility. Liveness healthcheck consumers use HTTP success status.
No domain rule or database write is introduced, so this response formatting
belongs in the route. Do not deploy/rebuild Compose during the focused check:
pytest exercises the changed source directly. After an actual accepted change,
inspect `git diff` and run the full suite before any commit or deployment.

## Verify the preparation without applying the live edit

```sh
python3 _internal/final/demo/verify_defense.py --run-dir /tmp/clearfolio-defense-change
```

This copies only source/test directories and the test configuration outside the
repo, adds the proposed test there, measures a genuine red then green run, and
retains both logs. It never copies `.env`, the Git directory, course sources or
credentials. SHA-256 checks confirm that the real route and contract stayed
unchanged. It retains the copy for inspection and does not commit or submit it.
If source anchors change, the script fails and the prepared example needs review.

If asked for a different change, explain the intended behavior, write a focused
test at its HTTP/service seam, implement the smallest edit, run that test, then
explain its limitations. Do not replace a requested live edit with this script.

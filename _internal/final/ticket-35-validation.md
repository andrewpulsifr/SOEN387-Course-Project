# Issue #35 validation

Review base: `d689931b447586158a91ac7dd08d0b57cfba8e10`.
Spec: <https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/35>.
Standards: `AGENTS.md`, `docs/agents/course-sources.md`.

The four implementation commits cover admission, bounded processing and pure
validation, immutable capture intent, then durable compensation and deployment.
A closing documentation commit records review and final validation without
rewriting the fix commit referenced by the correction journal.

## Evidence

| Acceptance area | Evidence |
| --- | --- |
| Atomic admission, exact replay and rollback | `tests/test_async_admission.py`; live conformance |
| Legacy guards, ownership and preservation | `tests/test_legacy_upgrade.py`; existing proposal/scenario checks |
| Saved dates, valuation and oracle | `tests/test_analysis_prices.py`; `tests/test_scenarios.py`; history/risk checks |
| Claim exclusion, rollback and stored backoff | `tests/test_analysis_worker.py` |
| Visible immutable intent, same-key recovery, stale and dead-session writes | `tests/test_capture_recovery.py` |
| Compensation phase, void-only reclaim, separate budgets and both dead letters | `tests/test_compensation.py` |
| Defaults, configuration and malformed transition responses | `tests/test_worker_configuration.py` |
| Real QUEUED/RUNNING/READY/FAILED workspace | `tests/test_browser_async.py`; existing browser workflow checks |
| Separate worker/provider deployment and offline demo | Compose definitions; full-suite demo launcher checks |

## Review

Standards axis: no actionable documented-standard violations or heuristic
smells. Course source checksum verification passed. The parent process verified
the required pre-coding Class alignment comment directly because the nested
review environment could not reach GitHub.

Spec axis initially found one P1: `IdleInTransactionSessionTimeout` inherits
`InternalError` and escaped the worker's session-loss handler. Fixed in
`c65a909f6dfe90ebe23e0bc61907d9bf033483cc`, with a real PostgreSQL regression
that failed before the correction and now proves rollback, abandonment and
successful reclaim by the same worker. Journal correction: X-0064.

Final spec and standards rechecks both found no remaining actionable findings.

| Command | Final result |
| --- | --- |
| `python3 -m pytest` | 850 passed, 0 failed, 0 skipped; 225.89 seconds; real PostgreSQL, provider processes, Chromium and isolated Docker demo projects |
| `python3 tests/run_conformance.py` | 29 exercised, 13 named in-process exemptions, 0 untested |
| `python3 -m pytest tests/test_capture_recovery.py tests/test_analysis_worker.py tests/test_worker_configuration.py -q --tb=short --show-capture=no` | 18 passed, 0 skipped, including the real idle-session regression |
| `git diff --check` | Passed |

Class alignment journal: D-0153. The changed-path list below matches the complete
diff against START. All four implementation commits use Conventional Commits;
the closing validation commit carries `Closes #35` on its final line.

## Limits

The provider owns in-memory holds and keyed results. Worker recovery does not
prove recovery from a simultaneous provider restart. Rolled-back attempts do
not consume the committed budgets. Final Apply-versus-intent ordering and the
standalone worker process crash proof belong to their later slices, as issue
#35 explicitly states. The existing database restart harness remains outside
pytest and was not run here because it restarts the owner's running database.

## Changed paths

```text
.env.example
README.md
_internal/docs/project-journal.md
_internal/final/ticket-35-validation.md
clearfolio/analysis.py
clearfolio/db/analysis.py
clearfolio/db/health.py
clearfolio/db/migrations/004_analysis_outbox.sql
clearfolio/db/proposals.py
clearfolio/integrations/__init__.py
clearfolio/integrations/prices.py
clearfolio/routes/scenarios.py
clearfolio/services/analysis.py
clearfolio/services/health.py
clearfolio/services/keyed_commands.py
clearfolio/services/proposals.py
clearfolio/worker.py
compose.demo.yaml
compose.yaml
contracts/clearfolio-openapi.yaml
docs/accepted-design.md
docs/async-analysis.md
docs/final-http-contract.md
docs/price-provider.md
frontend/workspace.js
scripts/demo.py
scripts/demo_curl.sh
scripts/run_restart.py
tests/conformance.py
tests/live_server.py
tests/race_harness.py
tests/test_analysis_prices.py
tests/test_analysis_worker.py
tests/test_async_admission.py
tests/test_browser_analysis.py
tests/test_browser_async.py
tests/test_browser_commit.py
tests/test_browser_proposals.py
tests/test_browser_scenario.py
tests/test_browser_workspace.py
tests/test_capture_recovery.py
tests/test_compensation.py
tests/test_contract.py
tests/test_demo_launcher.py
tests/test_frontend_boundary.py
tests/test_idempotency.py
tests/test_legacy_upgrade.py
tests/test_migrations.py
tests/test_readiness.py
tests/test_scenarios.py
tests/test_startup.py
tests/test_worker_configuration.py
```

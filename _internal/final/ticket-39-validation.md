# Ticket #39 validation

Spec: GitHub issue #39, “Run the four services with health and correlated logs”.
Review base: `0eb6edda75bba423210c09ffa307f6785d28123d`.
Reviewed implementation: `1d81c1e` (unpushed candidate). Final amendment adds
only the journal/review record and closing message; runtime code is unchanged.

## Checks

- `python3 -m pytest`: **929 passed, 0 skipped**, real PostgreSQL, including
  Chromium and disposable Compose demo checks; 282.50 seconds.
- `python3 _internal/final/check_ticket39.py`: **7 acceptance groups passed,
  0 skipped**. Clean disposable Compose starts four healthy services, keeps
  provider internal, detects a SIGSTOP-stalled heartbeat, detects database loss
  while API liveness remains 200, and recovers. READY/FAILED/dead-letter logs
  correlate through real processes and HTTP. Provider outage exhausts exactly
  three processing plus three void attempts while API/worker remain healthy.
  Sentinel credentials, subject, personal fields, and header/body/query values
  are absent from live logs and errors. Trace: `ticket-39-live.json` (30 events).
- Focused correlation, health, configuration, API and layering checks:
  **69 passed, 0 skipped**. Correlation/compensation/provider/recovery checks:
  **58 passed, 0 skipped**. Updated rollback/race fault proofs: **2 passed**.
- `git diff --check`: passed. Boundary scan: no real Drive path or attribution.

Initial sandboxed checks failed to launch Chromium/build Docker; reruns outside
the sandbox executed every check. The first review launcher used an unavailable
model; invocation-only overrides allowed both independent reviews to finish.
These environment failures are journaled. Two old tests expected exception text;
they now prove controlled errors and rollback without requiring disclosure.

## Standards

Standards-only review of the full diff and commit list found no actionable
documented-standard violations or concrete baseline smells. Tests were not run;
no files were changed.

Standards: `AGENTS.md`, `docs/agents/course-sources.md`, the class-alignment and
Codex fallback runbooks, and the code-review skill's smell baseline.

## Spec

Spec axis only: no actionable missing or partial requirements, scope creep, or
incorrectly implemented requirements found. Reviewed the full diff, commit list,
and supporting code/tests; did not rerun tests or live checks.

Summary: Standards **0 findings**; Spec **0 findings**. The implementer's
full-diff, readability, documentation and course-alignment pass found no
remaining actionable findings. No review corrections or rejections were needed.

## Changed paths

```text
.env.example
Dockerfile
Dockerfile.provider
README.md
_internal/docs/project-journal.md
_internal/final/check_ticket39.py
_internal/final/ticket-39-live.json
_internal/final/ticket-39-validation.md
clearfolio/integrations/prices.py
clearfolio/routes/errors.py
clearfolio/routes/request_log.py
clearfolio/services/analysis.py
clearfolio/worker.py
clearfolio/worker_health.py
compose.demo.yaml
compose.yaml
docs/async-analysis.md
price_provider/app.py
service_logging.py
tests/test_commit.py
tests/test_compose.py
tests/test_correlated_logs.py
tests/test_races.py
tests/test_worker_health.py
```

## Limitations

Provider holds remain in memory. Terminal log lines can be lost if the worker
crashes immediately after committing; PostgreSQL remains authoritative. Live
outage checks used a disposable project, removed afterwards, and did not restart
the owner's ordinary running stack.

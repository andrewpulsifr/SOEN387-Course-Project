# Workspace revisions (#50)

Issue #50 under parent #45. Review base:
`6724fc4d29104d45f82d6c2b5910d700045bc23f`.
The interrupted run's three commits and both uncommitted files were retained.
The existing Class alignment comment was read and not posted again.

## Acceptance evidence

- The Chromium revision suite edits DRAFT terms at the same URL, reloads the new
  revision, inspects old terms, verdicts and scenarios, and asserts Analysis
  required until an explicit admission. Every mutation carries the displayed
  revision. Old READY evidence and approval cannot enable Apply for new terms.
- Independent Writer contexts exercise Awaiting my review, a required change
  reason, a request remaining visible and the same reviewer clearing it. Apply
  explains missing analysis, approval, outstanding requests and stale Portfolio.
  Portfolio-only refresh retains approval; explicit new analysis uses its version.
- Stale edit, analysis, review and Apply intents each receive a conflict and
  recover through reads without an automatic resend or extra persisted effect.
  A held real edit response proves in-flight locking and lost-response recovery.
- Real worker/provider tests show QUEUED, READY and FAILED. A late old result
  remains historical; SQL readback verifies immutable revision association and
  saved JSON. Historical failures, including missing optional failure metadata,
  cannot hide analysis for a new revision.
- Cancel sends no Apply. Confirmation sends one revision-bound keyed request;
  the receipt, applied scenario provenance and updated Portfolio are checked.
  Reload and a second Writer restore the original receipt through authenticated
  GET `/groups/{g}/proposals/{p}/receipt`. This separate operation preserves closed
  legacy response schemas and exact replay. It reuses the saved keyed outcome and
  ledger scenario, never today's holdings, and writes nothing. Missing historical
  outcomes remain unavailable. Receipt read failure recovers on explicit refresh;
  a delayed success after an outsider signs in cannot restore protected content.
- Existing browser helpers now wait for rendered proposal/scenario state after
  the revision-aware read. Draft fields are scoped to their form, and scenario
  labels and already-applied conflict recovery assert the current behavior.
  Authorization, exact replay, late-response and ledger assertions remain intact.

## Checks

- Initial focused resumed revision suite: **6 passed, 0 skipped**.
- Receipt HTTP regressions: **4 passed**, including process reopen, later Portfolio
  changes, membership loss, missing saved outcomes and JSON infrastructure errors.
- Receipt failure/obsolete-identity Chromium regression: **1 passed**.
- Existing proposal Chromium regressions after rendered-state corrections:
  **4 passed**. Apply/replay and inventory follow-up: **8 passed**.
- `python3 /tmp/ticket50_live.py`: **passed**. A disposable
  `clearfolio-ticket50` Compose project used `.env.example` values and generated
  demo session configuration. The real API, worker and separately deployed mock
  provider exercised the revision workflow in independent Chromium profiles,
  confirmation, reopened receipts, exact-byte replay, narrow layout/provenance and
  copied-link 404. The 390 px screenshot was inspected and has no horizontal
  overflow. Only that project's containers, network and volume were removed in
  `finally`; the main volumes, `.env` and credentials were untouched.
- `python3 tests/run_conformance.py`, invoked by the isolated harness:
  **67 exercised operation/status pairs, 23 named infrastructure exemptions,
  0 untested pairs**. Receipt 500/503 exemptions have explicit fault-injection
  coverage in `tests/test_proposal_receipts.py`; exemptions are not pytest skips.
- `python3 scripts/course_source.py verify`: **clean**.
- `git diff --check`: **clean**. Supporting evidence stays under the excluded
  `_internal` directory; submitted documentation points only to submitted files.

- Final `python3 -m pytest`: **1,059 passed, 0 skipped**, 360.53 seconds, against
  real PostgreSQL, Chromium and the suite's disposable Compose projects. All
  implementation and browser assertion changes preceded this release run.

Development runs were red while browser expectations and review findings were being fixed;
they are not release evidence. The first resumed sandbox run had six Chromium
setup errors (MachPort permission denied); host execution resolved them without
changing browser configuration. I-0151 records the environment failure.

## Review and decisions

Both axes ran in separate, sequential, read-only `codex exec review` processes
against START, with the exact #50 body and `AGENTS.md` plus
`docs/agents/course-sources.md`. They did not run tests or modify files.

### Standards

The first run found missing inventory registration. The resumed run found two
evidence gaps: schema checks for stale commands and contract/SQL checks for the
worker-backed historical result. All were corrected. Re-review reported:

> No actionable Standards-axis findings identified in the committed or
> uncommitted diff.

### Spec

The first run found Apply enabled without current approval; the resumed run
found the receipt lost on reopen. Both were corrected, with failing regressions
before fixes. Final review reported:

> The Spec-axis review found no actionable requirements gaps or incorrect
> implementations in the final diff.

All fixed findings, including self-review corrections to browser synchronization,
are recorded through `scripts/journal.py`: X-0106–X-0113. D-0193 records
`Class alignment #50` after review. The clean verified CR-32 row supports the
contract/live-HTTP pattern, and CR-43 the successful integration demonstration.
Browser interpretation of revision evidence is EXT; product review gates are ENG.
Successor ADR-0013 and D-0189 govern revision validity under D-0178/I-0134.
ADR-0014 and D-0192 add the separate saved-receipt read, preserving independent
review, author Apply, freshness, exact replay and worker guarantees.

## Changed paths

```text
README.md
_internal/docs/project-journal.md
_internal/final/ticket-50-validation.md
clearfolio/db/proposals.py
clearfolio/routes/proposals.py
clearfolio/services/proposals.py
contracts/clearfolio-openapi.yaml
docs/adr/0013-proposal-revisions-and-review-history.md
docs/adr/0014-readable-saved-apply-receipts.md
docs/control-inventory.md
docs/final-http-contract.md
frontend/index.html
frontend/workspace.css
frontend/workspace.js
tests/conformance.py
tests/test_browser_analysis.py
tests/test_browser_commit.py
tests/test_browser_proposals.py
tests/test_browser_stale.py
tests/test_browser_workspace_revisions.py
tests/test_contract.py
tests/test_control_inventory.py
tests/test_proposal_receipts.py
```

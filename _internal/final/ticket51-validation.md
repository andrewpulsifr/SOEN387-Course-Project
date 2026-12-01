# Portfolio historical analysis (#51)

Issue #51 implements slice 6 of parent #45. Review base:
`7ec395dba847cc26749b944e9f82fb76902a6e5b`.

## Acceptance evidence

- OpenAPI was authored before handlers. Authenticated
  `GET /groups/{g}/portfolio/history` returns one nested Portfolio snapshot and
  configured-fixture provenance with a single history series. The existing
  Portfolio representation is unchanged. The service reuses the authorized
  read-only REPEATABLE READ loader and calculates after the snapshot is copied.
- Public HTTP tests run with both `prices-v1` and `prices-demo-v2`, without any
  provider or worker. They compare cash-inclusive growth and rolling risk with
  independent rational arithmetic and the reviewed literal oracle, and verify
  initial 100, warm-up nulls and all-cash true zeros. Current membership and
  cross-group denials are checked. Read counts for scenarios, outbox, ledger and
  keyed outcomes remain unchanged. Fault injection validates JSON 500/503.
- A controlled concurrent database change between snapshot statements proves
  that the old version keeps its own cash/holdings/history; the next read uses
  the new allocation. Chromium holds a real old history result, changes the
  snapshot and account context, renders the new result, then delivers the old
  success with AbortController disabled. It cannot restore old chart points.
- The Portfolio sheet uses one response for cash, shares, version and chart,
  between the summary and Holdings. The shared renderer owns a separate root,
  ID prefix and inspection state. Keyboard inspection crosses the 19/20-return
  warm-up boundary, pointer inspection chooses a saved date, the disclosure
  lists 61 dates, and 390 px controls fit without horizontal page overflow.
  Failed and malformed reads clear the whole view and recover on explicit
  Refresh. The rendered-state helper now waits for the matching history version.
- A valid zero-cash empty Portfolio has undefined weights. Its authenticated
  read returns the snapshot and provenance with `history: null` and
  `unavailableReason: ZERO_PORTFOLIO_VALUE`. HTTP and Chromium regressions first
  reproduced the 500, then verified snapshot visibility, no fabricated plot and
  recovery after a positive cash snapshot. The contract requires the unavailable
  shape only for zero total value and requires dated history otherwise.
- A real provider-backed SELL 1 A receives independent approval and author
  confirmation/Apply. Portfolio refresh shows CAD 200, no shares, version 1,
  flat growth 100 and defined zero risk after warm-up. The proposal detail keeps
  its saved pre-Apply paired evidence. Existing paired-history tests retain
  legacy READY-without-history, invalid-history and obsolete-response coverage.
- ADR-0015 and D-0195 document the dedicated local read, model, units,
  assumptions, synthetic basis and limits. ADR-0006 freshness and ADR-0009 worker
  guarantees remain intact. The follow-up's sign-in, Write and revision
  supersessions already live in ADR-0011/0012/0013; #51 does not reopen them.

## Checks

- Test-first history HTTP regressions failed on the absent endpoint before
  implementation; the new Chromium regression failed while the workspace still
  requested only the original Portfolio read.
- `python3 -m pytest tests/test_portfolio_history.py tests/test_history.py -q`:
  **25 passed, 0 skipped**.
- Focused contract/history/conformance/layering run: **101 passed, 0 skipped**.
- Focused new-history/existing-workspace/paired-history Chromium run:
  **12 passed, 0 skipped**.
- `python3 -m pytest tests/test_conformance.py tests/test_portfolio_history.py -q`:
  **9 passed, 0 skipped**, after the named-evidence correction.
- First full `python3 -m pytest`: **1,068 passed, 0 skipped**, 372.30 seconds.
- Final release `python3 -m pytest`, after all implementation, contract,
  browser-helper and zero-value changes: **1,070 passed, 0 skipped**,
  **383.84 seconds**. The final collection includes both zero-value regressions.
- Zero-value review-fix public HTTP/Chromium run: **9 passed, 0 skipped**.
- An in-progress repeat collected the earlier 1,068 tests before PH-07 was
  added, then read the updated inventory: **1,067 passed, 1 inventory mismatch**.
  This is development evidence, not the final release run. A fresh full
  collection after the review fix includes both new zero-value regressions.
- `python3 _internal/final/ticket51_live.py`: **passed**. The disposable
  `clearfolio-ticket51` Compose project used only `.env.example` development
  values, fresh generated session configuration and free ports. Chromium
  exercised controls and provider-backed Apply/refresh. Provider inspection
  confirmed exactly one capture for the scenario, with no additional history
  charge. The post-review repeat also verified zero-value snapshot access and
  recovery on the deployed service. Live conformance: **70 exercised pairs, 25 named infrastructure
  exemptions, 0 untested pairs**. These exemptions are not pytest skips.
  Teardown removed only that project's containers, network and volume in
  `finally`; `.env`, credentials and the main project's volumes were untouched.
- The live 390 px screenshot was inspected: the one-series controls, charts and
  disclosure fit the viewport; the long open data table scrolls vertically.
- Source verification and diff checks are clean. Supporting material stays
  under export-ignored `_internal`; submitted links point to submitted files.

## Review

Both independent read-only `codex exec review` processes reviewed the diff
against START, using the exact #51 body as Spec and `AGENTS.md` plus
`docs/agents/course-sources.md` as Standards. Tests were run separately.

Standards: **No actionable Standards-axis findings remain.**

Spec: one P2 finding, **zero-value Portfolio access**, was reproduced through
HTTP and Chromium before fixing it in `b404335`. The service now returns explicit
unavailability while preserving the snapshot; the contract, UI, ADR and controls
  document that boundary. Final re-review against START, including committed
  and working-tree changes, reports **no actionable Spec-axis findings remain**.

Both final review processes exited 0. Three findings were fixed and journaled:
two self-review evidence/synchronization corrections and the Spec zero-value
case. No findings were rejected or left unresolved.

Self-review corrections X-0114 and X-0115 record the stronger rendered-state
helper and precise infrastructure evidence label; X-0116 records the fixed Spec
review finding. D-0196 records Class alignment
#51 after review. CR-08 and CR-63 original notes were opened through
`scripts/course_source.py`; the mathematical model and presentation remain ENG.
I-0152 and I-0153 record recovered process-inventory and Chromium sandbox limits.
Readability and documentation passes retained thin routes, shared calculation
and chart controls, explicit method labels and closed legacy schemas.

## Limitations

The chart is a synthetic current-allocation illustration, not a ledger time
series, market data or a forecast. No service deployment or main-stack provider
configuration was changed. Live deployment checks used the isolated project.

## Changed paths

```text
GLOSSARY.md
README.md
_internal/docs/project-journal.md
_internal/final/ticket51-validation.md
_internal/final/ticket51_live.py
clearfolio/analysis.py
clearfolio/app.py
clearfolio/routes/portfolio.py
clearfolio/services/portfolio.py
contracts/clearfolio-openapi.yaml
docs/adr/0015-current-allocation-history.md
docs/control-inventory.md
docs/final-http-contract.md
frontend/history-chart.js
frontend/index.html
frontend/workspace.js
tests/conformance.py
tests/test_browser_analysis.py
tests/test_browser_commit.py
tests/test_browser_history.py
tests/test_browser_portfolio_history.py
tests/test_browser_proposals.py
tests/test_browser_sign_in.py
tests/test_browser_stale.py
tests/test_browser_workspace.py
tests/test_conformance.py
tests/test_contract.py
tests/test_control_inventory.py
tests/test_demo_launcher.py
tests/test_portfolio_history.py
```

# Proposal workspace and detail navigation (#47)

Spec: issue #47 under parent #45. Review base:
`e72487d500c9fb27f8ae7acb9c16f423933e3150`.
Implementation: `b53e693`; review fix: `2b47d17`.
The closing commit adds verification records and updates the inventory's keyboard actions.

## Checks

- Final `python3 -m pytest`: **1003 passed, 0 skipped**, 310.87 seconds,
  against real PostgreSQL and Chromium. The earlier full run passed the same
  1003 tests in 307.11 seconds. No tests were removed or skipped.
- Focused navigation, proposal, analysis, history, review, Apply, stale-response
  and Portfolio browser regressions: **31 passed, 0 skipped**.
- Test-first navigation tests initially failed both missing navigation/detail
  behaviors. The independent review regression then failed its URL assertion;
  after the fix, `python3 -m pytest -q tests/test_browser_navigation.py`
  passed **2 tests, 0 skipped**.
- Disposable Compose and Chromium: `python3 /tmp/ticket47_live.py` passed the
  provider-backed READY scenario, independent approver review, author Apply,
  receipt, COMMITTED author-list row, linked detail, Back/Forward, narrow layout
  and refreshed Portfolio checks. The script was a temporary local harness.
- `python3 tests/run_conformance.py`, with its database on that disposable
  project: **54 exercised pairs, 17 existing named infrastructure exemptions,
  0 untested pairs**. No public JSON schema or API operation changed.
- `python3 scripts/course_source.py verify`: no checksum warnings.
- `git diff --check`: clean.

The full suite includes the packaged offline demo, Swagger/curl contract
consumers, all scenario lifecycle states, provider failure and recovery,
legacy READY summaries without history, saved chart values and provenance,
current review permissions, Apply/replay, concurrency and group isolation.
The new Chromium tests exercise separate page URLs, default/alternate filters,
counts, empty states, creation redirects, linked rows, reloads, Back/Forward,
refreshing from the collection into detail, and copied-link denial on entry and
reload from another group's independent browser context. They also exercise
the shared renderer with one saved series. Existing paired-history tests retain
their saved-value, keyboard, pointer, warm-up, narrow layout and legacy assertions.

Portfolio helpers now wait for rendered state before reading it. They retain
visibility assertions on the active Portfolio page and assert the rendered
empty-state flag when comparing an inactive page's snapshot. The final narrow
chart screenshot was visually inspected; series labels fit after increasing
the SVG's right margin.

The `clearfolio-ticket47` project used `.env.example` development values and
temporary demo session configuration. Its containers, network and only its own
database volume were removed in a finally block. `.env`, credentials and the
main project's volumes were not changed. Launcher tests cleaned up their own
separate projects as well.

## Review and course alignment

Two independent read-only `codex exec review` processes reviewed the complete
START-to-candidate diff along the code-review skill's separate axes:

- Standards: no actionable findings on either pass.
- Spec: one initial P2 finding. Refresh proposal could load partial detail on
  `/proposals`, hiding analysis and Apply. `2b47d17` selects the canonical detail
  URL before reading; its Chromium regression went red, then green. The final
  full-diff Spec review found no remaining actionable findings.

The implementer also completed readability, documentation and final-diff passes.
D-0184 records `Class alignment #47`; D-0185 records final verification.
X-0088–X-0093 record fixed self-review and independent findings. I-0139–I-0141
record sandbox process, Chromium and Docker failures and the successful use of
the command sandbox exception for required validation.

Original Chapter 2 §§2.2 and 2.7 PDF pp4 and 16, the reference `listEvents`
example L13–39, and Chapter 5 §5.3 PDF pp4–5 were inspected through the registered
source workflow. CR-76 supports filtered, object-wrapped collections; CR-08
supports the retained layering. Navigation and chart presentation are ENG under
D-0178. This slice retains ADR-0007's current permissions and immutable terms.
Parent #45 assigns successor ADRs to #46, #48 and #49; #47 requires none.
Shared Write permission, revisions and the authenticated portfolio chart read
remain their respective follow-up slices.

## Changed paths

```text
README.md
_internal/docs/project-journal.md
_internal/frontend/evidence/proposal-navigation-47.md
clearfolio/routes/workspace.py
docs/control-inventory.md
frontend/history-chart.js
frontend/index.html
frontend/workspace.css
frontend/workspace.js
tests/demo_browser.py
tests/test_browser_analysis.py
tests/test_browser_commit.py
tests/test_browser_navigation.py
tests/test_browser_proposals.py
tests/test_browser_reviews.py
tests/test_browser_stale.py
tests/test_browser_workspace.py
tests/test_control_inventory.py
tests/test_demo_launcher.py
tests/test_frontend_boundary.py
tests/test_workspace.py
```

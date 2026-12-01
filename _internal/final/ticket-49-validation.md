# Revision-aware proposal backend (#49)

Spec: issue #49 under parent #45. Review base:
`25cb5818be87639a777c61a7111cac16be4c29e5`.

## Behavior and verification

- OpenAPI was authored and committed before backend implementation. The initial
  live HTTP test failed on the absent revisions operation. Revision history is
  explicit at GET `/groups/{g}/proposals/{p}/revisions`; author edits POST complete
  terms plus `expectedRevision` to that same path. Closed legacy response schemas,
  saved command status/bodies and the unedited proposal flow retain their shapes.
- Migration 007 backfills revision 1 and preserves historical IDs, draft Portfolio
  versions, scenario inputs/results, latest reviews, keyed outcomes and ledger.
  The populated upgrade is checked before and after two independent API processes.
  Unknown authors stay unknown and cannot edit. The Write migration regression
  now populates its actual old schema directly, so the new binary is never run
  against missing revision columns; every historical column remains compared.
- HTTP tests cover no-op edits, same identity, history, stale/unaware commands,
  fresh analysis after edits, late older-revision READY results, current-revision
  approval, cross-revision requests, the same reviewer clearing a request,
  Portfolio-only refresh, exact replay, mismatch and atomic rollback. Public HTTP
  races observe PostgreSQL wait edges for two edits, review/admission across an
  edit, and both edit-versus-Apply orderings, with at most one ledger effect and
  no negative cash or holdings.
- Focused final run:
  `python3 -m pytest tests/test_revisions.py tests/test_revision_locking.py tests/test_revision_upgrade.py tests/test_browser_revisions.py tests/test_conformance.py -q`
  — **37 passed, 0 skipped**. It includes the final replay-precedence regressions,
  which first failed with 422 instead of the documented 409 mismatch.
- Final `python3 -m pytest`: **1,046 passed, 0 skipped**, 353.44 seconds, against
  real PostgreSQL, Chromium and the suite's disposable Compose projects.
- `python3 /tmp/ticket49_live.py`: **passed**. A disposable `clearfolio-ticket49`
  Compose project used values from `.env.example`, generated local demo session
  configuration and independent Chromium contexts. The actual container API,
  worker and provider exercised Swagger edits/history/stale conflicts, fresh
  revision analysis, request clearance, Apply and exact replay. Database, API and
  worker were restarted without removing their volume or restarting the provider;
  saved history, prior scenario results and keyed outcomes read back unchanged.
  Two profiles refreshed the resulting Portfolio, a copied cross-group detail
  link returned 404, and the narrow view had no horizontal overflow.
- `python3 tests/run_conformance.py`, invoked by the disposable harness:
  **64 exercised operation/status pairs, 21 named infrastructure exemptions,
  0 untested pairs**. The four new exemptions have explicit 500/503 fault-injection
  tests in `tests/test_revisions.py`; exemptions are not pytest skips.
- `python3 scripts/course_source.py verify`: no checksum warnings.
- `git diff --check`: clean. Final tree and commit-message checks precede push.

The disposable project's containers, network and only its own database volume
were removed in `finally`. The main stack's `.env`, credentials and volumes were
not edited or deleted. Restart durability was exercised in that disposable project;
the existing standalone script that restarts the main database was not invoked.

The initial sandbox full run could not start Chromium or write Docker's builder
activity file. Host execution permissions resolved those restrictions. An early
development full run overlapped implementation changes and is not baseline proof.
The next full run passed 1,042 tests and failed only on the already corrected
Swagger status locator, which had been loaded before the correction. The final
run above is the release check. Browser helpers were not weakened or changed.

## Review and course alignment

The code-review skill's Standards and Spec axes ran sequentially with read-only
`codex exec review` processes under the owner's one-agent restriction. Both used
the START-to-HEAD diff, issue #49's exact body, `AGENTS.md` and
`docs/agents/course-sources.md`. The configured review model was unavailable;
`--ignore-user-config` used supported CLI defaults without changing configuration.

### Standards

Initial review: no actionable Standards findings. Final review:

> No actionable Standards-axis findings were identified in the reviewed diff.
> This verdict is limited to the requested review scope; tests were not run.

### Spec

The initial review identified one P2 replay-precedence finding: a schema-valid
unsupported security or oversized quantity on an already bound edit key returned
`INVALID_TRADE` before detecting changed bytes. Commit `deef5cc` moves eligibility
behind the replay/mismatch lookup while retaining rollback for a new invalid
command. Its regression tests first failed, then passed. Final review:

> No actionable Spec findings were identified. The revision edit now checks trade
> eligibility after keyed replay or mismatch resolution; tests were not run as requested.

The implementer's readability, documentation and full-diff passes also corrected
the HTTP race seam, old-approval evidence, infrastructure evidence labels, Swagger
status locator and empty-holdings assertion. All six fixes are recorded through
`scripts/journal.py` as X-0100–X-0105. I-0147–I-0148 record the environment/review
configuration failures. D-0190 records `Class alignment #49` after review.

Original notes for CR-03/06/17/18/21/29/50 were opened through
`scripts/course_source.py`, with clean checksum verification. These support
contract-first live checks and compatibility, locking and version-check analogy,
same-transaction replay, ordered migrations and atomic outbox intent. Revision
selection is EXT; retained history and review gates are ENG under D-0178/I-0134.
ADR-0013 and journal pointer D-0189 supersede immutable terms/proposal-wide
approval in ADR-0007 and D-0108–D-0109, preserving independent approval, author
Apply, Portfolio freshness and ADR-0009 worker charging/compensation guarantees.

## Deployment boundary

Drain older application instances before enabling edits. Defaulted columns support
unedited older writers during preparation; older binaries cannot enforce revision
checks. Workspace edit controls are ticket #50; Swagger and curl can use the new
contract now. Pre-upgrade verdicts already overwritten cannot be reconstructed;
existing keyed responses stay preserved. No current holdings are substituted for
missing saved scenario history.

## Changed paths

```text
GLOSSARY.md
README.md
_internal/docs/project-journal.md
_internal/final/ticket-49-validation.md
clearfolio/db/migrations/007_proposal_revisions.sql
clearfolio/db/proposals.py
clearfolio/routes/proposals.py
clearfolio/routes/scenarios.py
clearfolio/services/errors.py
clearfolio/services/proposals.py
clearfolio/validation.py
contracts/clearfolio-openapi.yaml
docs/accepted-design.md
docs/adr/0013-proposal-revisions-and-review-history.md
docs/async-analysis.md
docs/final-http-contract.md
tests/conformance.py
tests/test_browser_revisions.py
tests/test_contract.py
tests/test_legacy_upgrade.py
tests/test_migrations.py
tests/test_revision_locking.py
tests/test_revision_upgrade.py
tests/test_revisions.py
tests/test_startup.py
tests/test_write_permission.py
```

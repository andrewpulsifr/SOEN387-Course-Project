# Shared group Write permission (#48)

Spec: issue #48 under parent #45. Review base:
`02a37b8177a04077d299e2401de5a3f39be7b8e4`.
Implementation: `61b76ee`. Test corrections: `0548b31`, `8f3f394`, `c6e8a17`.
The closing commit adds this verification record and the remaining journal entries.

## Outcome and checks

- Final `python3 -m pytest`: **1010 passed, 0 skipped**, 310.39 seconds,
  against real PostgreSQL, Chromium and the suite's disposable Compose projects.
- Test-first `tests/test_write_permission.py` initially failed the absent migration
  and the former member's missing review queue. Its final focused run passed
  **3 tests, 0 skipped**. The populated upgrade includes a non-seeded third group,
  a committed authored proposal, READY results, reviews, outbox, ledger and saved
  commands. All historical rows and membership keys remain equal after migration;
  an old draft key still returns its original saved response.
- The new two-profile Chromium cases went red on missing Write labels and guidance,
  then passed **2 tests, 0 skipped** in both author/reviewer directions. They assert
  drafting, READY analysis, service-derived queues, self-review 403, independent
  approval, non-author Apply 403, author receipt, refreshed Portfolio and one ledger
  effect. Existing copied-link and unknown-author regressions remain in the full suite.
- Focused migration, seed, legacy, review, Apply, contract and workspace regression
  run: **270 passed, 0 skipped**. Added alias restart checks: **2 passed**.
  Startup checks: **2 passed**. Frontend boundary checks: **8 passed**.
- `python3 /tmp/ticket48_live.py`: **passed**. A temporary harness built a disposable
  `clearfolio-ticket48` project with `.env.example` values and generated demo
  session configuration. Real container API/worker/provider and two independent
  Chromium contexts exercised both Writer directions, READY analysis, review queues,
  self-review and non-author Apply 403, author receipts, Portfolio refresh and a
  cross-group copied-link 404. Narrow layout had no horizontal overflow.
- `python3 tests/run_conformance.py`, invoked by that harness with its database on
  the disposable project: **54 exercised operation/status pairs, 17 existing named
  infrastructure exemptions, 0 untested pairs**. Exemptions are not pytest skips.
- `python3 scripts/course_source.py verify`: no checksum warnings.
- `git diff --check`: clean. Commit messages have no attribution trailers.

The first full run had four assertion/fixture failures (old Apply text, old role
read count, old migration count and an incorrect outbox table name); all were
corrected. The next run had six existing timing/environment failures: three browser
cases, two launcher builds unable to resolve Docker Hub, and the worker idle-timeout
case. The four timing cases passed unchanged together (**4 passed**); the complete
launcher module then passed (**4 passed**). The final full run above passed all
1010 tests without skips. Browser helpers were not weakened or changed.

The temporary project's containers, network and only its own database volume were
removed in `finally`. Launcher tests also cleaned up their disposable projects and
verified ordinary-project preservation. `.env`, credentials and main-project
volumes were not edited or deleted. The long-running main stack was not restarted.
The standalone container restart-durability script was not run for this slice.

## Review and course alignment

Independent read-only reviews used the complete START-to-HEAD diff and the
code-review skill's two axes, sequentially under the owner's one-agent constraint.
The exact issue body was supplied locally after the review sandbox could not
fetch GitHub. Final reports:

### Standards

> No actionable Standards-axis findings were identified in the committed diff,
> including the three subsequent test updates. Tests were not run as requested;
> the stated full-suite and live verification work remains in progress.

### Spec

> No actionable spec-axis findings were identified in the reviewed diff.
> Tests were not run, as requested.

Validation was subsequently completed as recorded above. The implementer also
completed readability, documentation and final-diff passes. X-0094–X-0099 record
six corrected self-review/validation findings. I-0142–I-0146 record process/browser
sandbox restrictions, unavailable review configuration, issue retrieval and
validation environment failures. D-0187 records `Class alignment #48`.

Original Chapter 8 section 8.5 PDF p7 and Chapter 6 section 6.8 PDF pp14–15 were
opened through `scripts/course_source.py`. CR-26 supports service-level ownership
checks; CR-29 supports ordered, recorded migrations. Database group checks are
EXT; the shared permission and revised 403 witness are ENG under D-0178/I-0134.
ADR-0012, with journal pointer D-0186, supersedes ADR-0007's separate approver role
while preserving independent approval, author-only Apply, legacy restrictions,
freshness and worker guarantees. No new course evidence row was needed.

## Deployment boundary

Migration 006 stores `write`; legacy `member`/`approver` database values remain
equivalent aliases. Seed validation accepts them without changing stored rows.
Older application instances do not understand `write` and must be drained before
enabling this workflow. Stable usernames and response shapes remain unchanged.
The authorization behavior change is explicit in both OpenAPI documents and ADR-0012.
Revisions and portfolio chart work remain in their owning follow-up tickets.

## Changed paths

```text
GLOSSARY.md
README.md
_internal/docs/project-journal.md
_internal/final/demo/defense.md
_internal/final/demo/sequence.md
_internal/frontend/evidence/shared-write-48.md
clearfolio/db/migrations/006_shared_write.sql
clearfolio/db/seed.py
clearfolio/services/portfolio.py
clearfolio/services/proposals.py
contracts/clearfolio-final-candidate.yaml
contracts/clearfolio-openapi.yaml
docs/accepted-design.md
docs/adr/0012-shared-group-write-permission.md
docs/control-inventory.md
docs/final-http-contract.md
frontend/index.html
frontend/workspace.js
tests/test_browser_commit.py
tests/test_browser_reviews.py
tests/test_frontend_boundary.py
tests/test_legacy_upgrade.py
tests/test_migrations.py
tests/test_proposal_lists.py
tests/test_reviews.py
tests/test_seed.py
tests/test_startup.py
tests/test_workspace.py
tests/test_write_permission.py
```

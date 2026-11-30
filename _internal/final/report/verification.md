# Final report verification (#42)

Service/review base: `a597eed055c0b47131e46adb43e853f6ada13b4e`.
Spec: GitHub issue #42. The requested #32 comments were also read; #42 is the
report spec. No service behavior, submitted documentation or credentials change.

## Deliverable and reproduction

- Source: `final-report.md`; renderer: `render_report.py`.
- Separate deliverable: `dist/clearfolio-final-report.pdf` (gitignored).
- `_internal/` is export-ignored by `.gitattributes`; neither report source nor
  verification tooling belongs in the service archive. The owner submits the
  PDF separately; this run does not submit or tag a release.
- Letter pages; 48-point side margins; 10.2-point body / 13.1-point leading;
  8.1-point monospace for requests, diagram and shell commands. Seven explicitly
  planned pages, with all nine required parts and no separate cover page.

Report generation dependencies were installed outside the checkout. They are
not runtime service dependencies. Reproduce from the repository root:

```sh
python3 -m pip install --target /tmp/clearfolio-report-deps reportlab==5.1.2 pymupdf==2.2
python3 -c "import sys,runpy; sys.path.insert(0,'/tmp/clearfolio-report-deps'); sys.argv=['render_report.py','dist/clearfolio-final-report.pdf']; runpy.run_path('_internal/final/report/render_report.py',run_name='__main__')"
python3 _internal/final/report/check_report.py dist/clearfolio-final-report.pdf
```

The checker uses the already installed `pypdf==6.9.2` (install that version with
`python3 -m pip install pypdf==6.9.2` if absent). PyMuPDF was used to render PNGs
outside the checkout, since Poppler is unavailable. PDF metadata records the
founder/title, not local paths. ReportLab embeds creation metadata, so byte hashes
can change on a rebuild without a content change.

## Test-first and measured checks

The report checker ran before authoring and failed on the missing source. The
first render failed its page-count check (eight pages); editing prose preserved
the nine parts at seven pages. The final checker passes: nine sections, seven
populated numbered pages, no replacement/black-square glyphs. PyMuPDF text bounds
also pass the page-margin check. All seven latest page PNGs were visually read:
no clipping, overlap, missing glyphs, orphan headings or unreadable diagram.
The delivered PDF SHA-256 is
`5b8c52dbe527050eb08633f053a6a991177de127ad7142a830553d8450a729e0`.
The report source and rendered content are unchanged after independent review.

| Command | Observed result, November 30, 2026 |
| --- | --- |
| `python3 scripts/course_source.py verify` | Exit 0, no missing/changed sources |
| `python3 scripts/course_source.py '<KB>/00-course-admin/project/SOEN387_CourseProject_2026.pdf' 4 5` | Original report instructions opened via helper |
| `python3 -m pytest` | 983 passed, 0 skipped, 299.90 s; real PostgreSQL, Chromium and disposable Compose checks |
| `python3 tests/run_conformance.py` | 39 exercised, 17 named infrastructure exemptions, 0 untested; exit 0 |
| `python3 tests/run_races.py` | 3 protected cases and 1 unsafe control passed; demo seed unchanged |
| Direct `validate_idempotency_key` check | Ordinary `abc` accepted, `abc` plus newline rejected: 2 checks passed |
| `python3 _internal/final/report/check_report.py dist/clearfolio-final-report.pdf` | 9 sections / 7 pages passed |

Initial restricted baseline: 934 passed, 1 failed, 48 browser setup errors, zero
skips. The Chromium Mach-port and Docker build restrictions were resolved by
running the unchanged full suite with approved local execution access (I-0129).
Filtered process inspection found no competing Claude driver. No restart proof
ran concurrently with pytest, and no main-project container was restarted here.

## Acceptance and evidence map

| Criterion | Report page | Source of claims |
| --- | --- | --- |
| CP-22a overview and solo scope | 1 | Product/workspace and API clients in README, frontend and tests |
| CP-22b operations and two generations | 1-2 | Served OpenAPI; docs/final-http-contract.md; tests/consumer_readers.py, test_consumer_compatibility.py, test_metric_compatibility.py; D-0155-D-0158 |
| CP-22c architecture/boundary | 2 | Actual routes -> services -> db; worker/analysis service; price adapter/provider; ADR-0008/0009 |
| CP-22d schema and contention | 3 | All five SQL migrations; ADR-0003/0007; current standalone races; test_apply_locking.py; 91d0c43 |
| CP-22e retry/crash/operator | 4 | docs/async-analysis.md, docs/worker-recovery.md; 644b2d2/a597eed; D-0174; #40 retained live trace and D-0170/D-0172; 97d260f |
| CP-22f trust boundaries/BOLA | 5 | test_apply.py's actual group-2 refusal/replay; hostile-input tests; live 403; provider inspection/control isolation; 91d0c43 |
| CP-22g/CP-24 actual corrections | 6 | Issues #2/#37/#38 prompts; X-0001, X-0002, X-0068, X-0075; 1b7f80a, 79d3f414, 91d0c43; D-0031 |
| CP-22h/CP-35 limits/future | 7 | Independent risk oracle and test_risk.py; ADR-0007/0009; approved metadata formatter deferral; provider restart limits |
| CP-22i environment/run/PDF | 7 | compose.yaml/.env.example, auth CLI, requirements-test.txt; current pytest/conformance/race commands; rendered inspection |

Historical observations are explicitly separated from this run's measurements.
The page-4 checkpoint timings are the final published #41 measurements in
docs/worker-recovery.md (11.754/13.750 and 12.875/15.372 seconds), not the earlier
capture run in D-0173. Provider process identity, result/charge counts and budgets
are recorded in the #41 proof guide and D-0174. The #40 operator observations
come from `_internal/final/ticket-40-live.json` and its validation notes; #39's
30-event trace comes from `ticket-39-live.json`. Those live checks and database
restart were not rerun for this report-only ticket.

Correction B distinguishes the historical documentation fix from current runtime
validation and the direct report-time check. It does not invent a historical
newline regression. The journal identifies the discoverers as review-agent,
not human; the report states that explicitly and never invents founder chat.
X-0068 supersedes X-0067's wrong fix pointer. Prompt excerpts retain wording with
typographic dashes normalized to ASCII. No course-source paths are copied into
the rendered report; course citations name chapters/sections only.

Course claims reuse unchanged, read CR rows, within their verified scope:
CR-01/03 (contract conformance), CR-06/33 (conditional compatibility), CR-17
(pessimistic lock), CR-22/26 (identity/ownership), CR-50 (atomic outbox), CR-52/54/55
(keying and compensation principles), CR-56 (human handoff). Budget numbers,
capture intent, provider credentials, review workflow and generation guards are
ENG/EXT, not stronger course claims. CR-34-42 are report requirements, reopened
at the original outline. No new evidence row or accepted design change is needed.

## Review

Two independent read-only `codex exec review` processes reviewed the complete
START-to-HEAD diff and commit list at candidate `f4946c7`. The final amendment
adds only journal and verification records; report source, renderer, checker and
delivered PDF remain unchanged. Both reviews used the exact saved #42 body and
local evidence. No tests were rerun by reviewers and no files were changed by them.

Standards (AGENTS.md, docs/agents/course-sources.md, class-alignment/fallback
runbooks and the two-axis skill's Fowler baseline):

> Zero Standards-axis findings: no actionable documented-standard violations or
> Fowler smells. Reviewed the full diff and commit list, submission exclusions,
> course labels and verified source support, citations, journal evidence, and
> separate seven-page PDF. Post-review finalization gates were excluded as
> requested; no tests were run.

Spec:

> Zero actionable Spec-axis findings. The seven-page report covers the requested
> nine parts, and the provider, race, crash and correction claims align with the
> inspected implementation and retained evidence. Post-review finalization gates
> were excluded as requested; no tests were run.

The implementer's full-diff, readability, documentation and evidence passes
corrected migration inventory, newline-regression attribution and the security
example's identity before that candidate. Each is recorded in X-0078-X-0080,
using the fixed report snapshot SHA before this journal/verification amendment.
No independent findings needed fixes or rejection. Class alignment #42 is D-0176.

Post-commit `python3 -m pytest tests/test_submission_package.py -q`: **5 passed,
0 skipped**. An actual `git archive` ZIP from the candidate also excludes all
report source/tooling and the separate PDF. The source-checker and PDF page/text
bounds checks pass. `git diff START...HEAD --check` passes; all five changed paths
are supporting material. Final append-only journal/archive checks and clean-tree
verification are also performed before the single authorized push.

After recording D-0176 and X-0078-X-0080, `python3 -m pytest
tests/test_journal.py tests/test_submission_package.py -q` passed **22 tests,
0 skipped** in 1.15 seconds. The PDF fingerprint remained unchanged, and the
added-text scan found no real local/Drive paths or attribution trailers.

## Limits

This seven-page report summarizes selected evidence; it does not certify a public
deployment, durable provider memory or a completion deadline under repeated
crashes. The archive intentionally excludes the report and its tooling. The
owner retains submission/release responsibility.

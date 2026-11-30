# Demo and defense verification (#43)

Review base START: `897c87f2ab6df8cea59ed5f65bc28033bb6f54a9`.
Issue #43 is the spec; issue #32 comments were also read as requested. The only
GitHub mutation before the authorized final push is the required pre-coding
five-line `Class alignment` comment on #43. No service, contract, frontend,
credential, submitted documentation or submission operation changes in this ticket.

## Deliverables and checks

The first commit contains `slides.html`, `sequence.md`, the rehearsal runner,
evidence guard tests and recording player. The second contains `defense.md`,
the prepared test, isolated red/green verifier and this record. All new material
is under export-ignored `_internal/`. Recordings remain outside the checkout.
Readability and documentation passes checked every new file, the complete diff,
symbol locators, commands, source labels, factual claims and submission boundary.

| Command / check | Observed result on November 30, 2026 |
| --- | --- |
| `python3 -m pytest` | **983 passed, 0 skipped, 307.24 s**; real PostgreSQL, Chromium and disposable Compose checks |
| `python3 -m pytest _internal/final/demo/test_rehearsal.py -q` | **19 passed, 0 skipped**; corrupt race, failure, correlation and timing evidence rejected |
| `python3 -m pytest tests/test_browser_history.py -q` | **4 passed, 0 skipped**, 11.89 s |
| `python3 _internal/final/demo/verify_defense.py --run-dir /tmp/clearfolio-43-defense-20261130` | External copy only: **1 expected behavioral failure**, then **98 passed, 0 skipped**, 0.98 s green run; checkout route/contract fingerprints unchanged |
| `python3 _internal/final/demo/rehearse.py --run-dir /tmp/clearfolio-43-final-20261130` | Final source: **7 live groups passed, 0 skipped**, both disposable projects stopped |
| `python3 _internal/final/demo/rehearse.py --paced --run-dir /tmp/clearfolio-43-paced-20261130` | **7 live groups passed, 0 skipped**, measured **600.007 s**, actual defense cue gap **179.997 s**; both projects stopped |
| Final `verify_timing` applied to retained measured cues | Passed total-slot and actual-defense-reserve gates |
| Local Chromium render of `slides.html` | **3 slides**, 1440×900 viewport, zero overflow and external requests; all three screenshots visually inspected |
| `python3 _internal/final/demo/play_recording.py /tmp/clearfolio-43-paced-20261130/capture.cast` | Real capture fallback replay completed; pre-kill and recovered observations visible |
| `python3 scripts/course_source.py verify` | Exit 0, no missing/changed sources |
| Original outline §6.3, PDF p5 via `scripts/course_source.py` | CR-43–CR-48 requirements reopened; no new evidence row needed |

Test-first: rehearsal evidence tests initially failed collection because the
runner did not exist; timing cases failed before `verify_timing` existed. The
prepared defense test failed on the absent service field before edits in the
external copy. The real checkout still returns only `status: live`.

Restricted baseline: 934 passed, 1 failed, 48 browser setup errors, zero skips.
Chromium's macOS Mach-port launch and Docker access required local execution.
The first local baseline reached 982 passed / 1 failed / 0 skipped: an existing
browser-history cancellation allowlist assertion. Restricted/local suites had
briefly overlapped; the unchanged history file passed in isolation and the full
suite then passed without another pytest suite running. No test was weakened.
Environment failures and resolution are I-0130–I-0133. Process inventory showed
only the owner launcher for this ticket, not a competing ticket driver.

The first live smoke run passed workflow, failures and protected-race assertions
but failed recording PostgreSQL's numeric `sum(bigint)`. Integral cents are now
converted to an integer before JSON serialization. The failed run was retained;
the final complete live run passed. Self-review also replaced the assumed
defense reserve with a measured cue gap and a fail-closed check (X-0081).

## Real acceptance evidence

The external paced and final run directories contain `summary.json`,
`session.cast`, `capture.cast`, `workflow/comparison.json`, and separate workflow
and recovery `evidence.jsonl`, `compose.log` and `services.log`. The successful
paced evidence is also retained in the owner run folder as `rehearsal/`; its
absolute path is reported at completion. Full raw output is intentionally not
committed. The final timing guard is checked against the paced run's measured
cues; the final runner was separately exercised at full speed. The paced process
loaded its source before the final timing-summary hardening, so its original
summary used the planned reserve; verification uses the actual cue gap.

| Acceptance evidence | Actual observation |
| --- | --- |
| CP-23/33, workflow and historical comparison | Actual QUEUED before worker startup, then READY under `prices-demo-v2`. 61 saved history points; first growth indices 100. Last current/proposed growth 102.03675505890408 / 104.12526543335815; daily volatility 0.010113493402141266 / 0.00744322264916483. Historical observations, not forecasts. |
| CP-04/23/33, review and author Apply | Awaiting queue contains the proposal. REQUEST_CHANGES blocks actual author POST with 409 CHANGES_REQUESTED. Independent approval then actual non-author 403 FORBIDDEN. Author receives 201, CAD0, A1/B1, version 1. |
| CP-23/33, replay and correlation | Exact keyed admission replays after Apply with same 202, body, Location and X-Request-ID. Retained trace contains admission, claim, snapshot/capture and job.ready for `demo-43-1`. |
| CP-23/33, transient failures | Fresh SELL 1 A drafts recover from a single keyed 503 and a lost snapshot reply on processing attempt 2. Each provider hold is CAPTURED with chargeCount 1; portfolio/holdings/ledger unchanged by analysis. |
| CP-23/33, persistent capture failure | Three capture 503s; processing count 3, void count 1, outbox done. Provider confirms VOIDED, zero charges. Member sees FAILED/PROVIDER_UNAVAILABLE and no comparison. |
| CP-23/33, shared-cash race | Two approved, independently authored CAD80 trades against CAD100/v0. Real simultaneous commits: one 201, one 409 STALE_PORTFOLIO/currentVersion 1. SQL confirms CAD20, C8, one ledger row totalling CAD80, v1. |
| CP-23/33, worker recovery | Provider CAPTURED/one charge while RUNNING, zero results, outbox pending. SIGKILL/restart only worker. READY, exactly one saved-intent result and completed outbox, same provider identity, one charge. Exact public-result equality and unchanged assets asserted by existing crash proof. |

The paced capture checkpoints were 350.593 s before kill and 352.664 s after
recovery (2.071 s apart), including setup in that proof's clock. Provider instance
`94cc452fe98e4b0aa774db24cc0ceecd` remained the same. These are measured observations,
not deadlines. The presentation clock starts later, after both stacks are ready.
The recording/player use monotonic event timestamps from real printed output;
there is no synthetic screen output, generated audio or claimed human speech.

Both projects use `.env.example` development values with ephemeral loopback
ports. Only their own workers are interrupted. Their scoped teardown uses
`down --timeout 3`, never `-v`; main-project containers and volumes are not
targeted. The final full-speed run has been torn down. Example signing/provider
credentials and bearer tokens were absent from the checked recordings/logs.
The paced project teardown also completed. The 737-byte capture recording's
SHA-256 is `5b2cffc399a7785e4816d9ae989fc1f40deeef05c64f8bd3a443b3d332ecdbea`.
Its real fallback replay completed successfully. The final fast execution took
13.357 s after preparation; this is not a claim about a spoken presentation.

`python3 -m pytest tests/test_journal.py tests/test_submission_package.py -q`
passed **22 tests, 0 skipped** in 1.19 seconds after the first commit. The final
candidate is checked again after post-review journal finalization.

## Review and finalization

Two independent read-only `codex exec review` processes reviewed the entire
START-to-HEAD diff and both commits at candidate `ee169b8`, using the exact #43
body, AGENTS.md, docs/agents/course-sources.md, class-alignment/fallback runbooks
and the code-review skill's Fowler baseline. Neither ran tests or changed files.

### Standards

> Zero actionable Standards findings: no documented-standard violations or actionable baseline smells. Reviewed the complete diff and commit log, applicable standards, source claims, archive boundary, and retained rehearsal/defense evidence. No tests, live rehearsals, container operations, or edits were performed.

### Spec

> Zero actionable Spec findings. Reviewed the complete diff, both commits, exact issue body, verification record and retained external evidence. The preparation covers the requested demonstrations, measured timing and defense reserve, real recovery recording, and externally verified focused change without applying it to the repository. No Standards review or tests were run.

Standards: 0 findings, no worst issue. Spec: 0 findings, no worst issue. There are
no independent findings to fix or reject. The final amendment appends only
journal/review/verification records; reviewed slides, runner and defense material
remain unchanged. Class alignment #43 is D-0177. Self-review corrections X-0081
and X-0082 record the measured reserve guard and the total-duration transcription
fix; X-0082 names the fixed candidate snapshot before the final journal amendment.

An actual HEAD `git archive` excludes the whole demo/defense folder. The journal
still has START's complete contents as a byte-for-byte prefix, all ten changed
paths are supporting material, and route/contract hashes still match the external
defense verifier's original hashes. `git diff START...HEAD --check` passes. The
last commit retains `Closes #43` as its final line. Only the unpushed HEAD is
amended; no remote commit is rewritten. Final clean-tree and journal/archive
checks precede exactly one plain `git push origin main`.

After the post-review journal entries, `python3 -m pytest tests/test_journal.py
tests/test_submission_package.py _internal/final/demo/test_rehearsal.py -q`
passed **41 tests, 0 skipped**, in 0.97 seconds. The full 983-test suite above
remains the validation for unchanged runtime/service code.

## Limits

This is a measured terminal rehearsal with allocated narration and individual
defense time. The founder still needs to speak, explain and make the instructor's
chosen change live. The prepared change was tested only in an external copy;
the checkout intentionally leaves it undone. Provider memory remains volatile,
and repeated crashed attempts can postpone completion. Temporary recordings
must be retained for defense day; this run does not submit any material.

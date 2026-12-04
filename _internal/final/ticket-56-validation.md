# Ticket #56 validation

Base: `9ac1f7c4d2559f44761f035357d6d88eab7853a1` on the existing `main`
checkout. #56 was the lowest eligible issue, had no open native blockers,
and #55 was observed CLOSED. The checkout was clean. The existing claim and
five-line Class alignment comment were posted once, before editing, and were
retained across the usage-limit interruption. No worktree, implementation
subagent, or #57 claim was created.

## Use

After the demo launcher and #55's seed command, run:

```sh
python3 _internal/final/demo/presenter.py
```

Keep the launcher's private `CLEARFOLIO_DEMO_PASSCODES` environment. The default
workspace/API links use 8387 and the operator link uses 8388. The welcome screen
includes the complete link inventory and a passcode setup hint. Usage, retry,
cleanup and isolated port overrides are in [presenter.md](demo/presenter.md).
The implementation uses only the standard library and the existing launcher
constants; the race subprocess retains its existing installed dependencies.

## Tests and live observations

The initial catalogue test failed because the runner did not exist. Subsequent
regressions were demonstrated failing before their fixes. The current focused
command is `python3 -m pytest -q _internal/final/demo/test_presenter.py`:
**8 passed**. This includes the catalogue/link inventory, cue order, reviewer
refresh, back/retry/skip/quit, paired resume invalidation, skip cleanup, failed
stop retry and a real PTY test proving child commands cannot consume console
keys and that canonical input and echo are restored.

All live projects were disposable `clearfolio-demo-runner56-*` projects on
separate loopback ports. They used prepared demo images and #55's unchanged
`seed_demo.py` command. No verification reset, stopped or recreated the default
presenter project or its operator helper.

| Check | Observed result |
| --- | --- |
| `--auto` on a fresh seeded project | All 15 catalogue entries displayed; terminal commands succeeded; browser cues explicitly labelled NOT PERFORMED. Full live API/SQL evidence, filtered Compose trace, scoped snapshot failure and race exit status 0. |
| Actual terminal navigation/failure | Space, back, retry, explicit skip and quit exercised through a PTY. Missing private sign-in configuration produced a displayed command failure. Skip kept a nonzero run status; quitting after pause restored the worker. |
| Separate two-profile browser workflow | Independent Chromium contexts signed in as A `g1-member` and B `g1-approver1`. A drafted BUY 1 C and admitted a real 202; visible GET state QUEUED while paused, then READY on resume. Proposed cash CAD80 and saved comparison inspected. |
| Review and revision | B refreshed its existing list and requested changes. A saved SELL 1 A as revision 2 at the same URL; revision history retained the original BUY terms and review. A analyzed revision 2; B independently approved it. |
| Security and author Apply | B's actual confirmed Apply returned 403 FORBIDDEN. A's Apply returned 201; reload showed the persisted receipt, CAD190, C×1, v2 and two ledger rows. The saved comparison remained at v1. |
| Failure and operator follow-up | One scenario-scoped snapshot 503 followed by 200, READY on processing attempt 2, one captured plan unit and complete assets/ledger unchanged. Chromium inspected the seeded Needs review case in the operator view. |
| Protected race | Existing unsafe control and three protected cases ran in generated test databases. Responses and reconciled final state printed; harness exit status 0. Demo assets/ledger stayed unchanged. |
| Interrupted fault installation | Injected a control-transport failure before installation. Real worker remained stopped and the admitted scenario remained QUEUED. Retry installed the fault on the same scenario, then produced READY/attempt 2/one charge without changing assets. |
| Retried earlier pause | Actual terminal back/retry after an initial resume caused the matching later resume to run again; the real worker was running at the end. |
| Failed worker stop | A real PTY injected a failed stop before Docker received it. The worker was observed still running; `r` then actually stopped it; `q` restored it. The terminal process exited 0 and its disposable project was stopped. |
| Submission boundary | Inspected an in-memory `git archive` of HEAD: no `_internal/` paths or presenter files were present. No final submission zip was produced. |

Local evidence is outside the checkout under the system temporary directory:

- `clearfolio56-jzjky2iz/auto.log` and `terminal-failure-navigation.log` retain the
  successful auto and original real-terminal checks.
- `clearfolio56-mt5jrn5h/manual-console.log` retains the complete two-profile
  walkthrough, live receipts, correlated events, failure, operator cue and race.
  The driver reached the final defense cue after all browser assertions passed.
  Its close helper then waited without draining PTY output; that verification
  helper was corrected, and exit/restore was checked separately. This was not
  reported as a completed instructor defense.
- `clearfolio56-zm27k9p1/summary.json` and the retained
  `/tmp/clearfolio56-live-regressions.log` record the live fault-installation and
  paired-resume regressions with the corrected PTY close helper.
- `/tmp/clearfolio56_verify.py`, `/tmp/clearfolio56_regressions.py` and
  `/tmp/clearfolio56_stop_retry.py` are the local verification drivers. Generated
  passcodes stayed in process memory; no bearer, passcode or service key value
  was written into these files, transcripts, commits or GitHub comments.
- `clearfolio56-p_n3n5fg/failed-stop-retry-quit.log` and
  `/tmp/clearfolio56-stop-retry.log` retain the final failed-stop retry and
  successful quit/worker-restoration check.

## Independent reviews

Every review used the pinned base and current diff, repository-only inspection
plus `/Users/andrewpulsifer/.agents/skills/code-review/SKILL.md`, with:

```sh
codex exec -m gpt-6.1-sol -c 'review_model="gpt-6.1-sol"' \
  -c model_reasoning_effort=high -s read-only review -
```

The first pair was interrupted by the usage limit and had no verdict. It was
not accepted as review approval. After the owner resumed, Standards reported no
actionable documented-standard violations or Fowler-baseline smells. A follow-up
Standards review confirmed the retry, reviewer refresh and stdin fixes and again
reported no findings.

Spec initially found two P2 defects: a repeated pause could leave resume cached,
and unsuccessful fault installation could release the scenario before retry.
They were fixed independently in `045da1a` and `f6e0540`. The follow-up found one
remaining P2: a failed stop itself was not reissued on retry. It was fixed in
`e8d4e7a`. The final Spec verdict states: no remaining actionable specification
defects, and all three prior findings resolved. No finding was rejected.

Other rehearsal/self-review fixes were independently committed: continuous
terminal mode (`c193d0a`), reviewer-list refresh (`899384d`) and stdin ownership
(`0a8f01d`). A final copy-only correction (`814d006`) names the observed
**Apply trade** button in both Apply cues. Journal X-0121 through X-0127 cite
each fix SHA. D-0213 is the required **Class alignment #56** entry.

## Full suite and final checks

The interrupted first process had no recoverable final result. The next retained
`python3 -m pytest` completed with **1 failed, 1,078 passed in 414.05 s**: an
unexpected aborted revisions GET remained in an existing browser-analysis
request-failure witness. The isolated test passed unchanged in 5.54 s. No
submitted runtime or existing test was changed to hide the failure. I-0167
records it. The final full-suite result, final review verdict, class-alignment
entry and final repository checks are recorded below before closure.

Final host run: **1,079 passed in 402.08 s (6:42)**, exit 0, retained at
`/tmp/clearfolio56-full-suite-final.log`. The final focused presenter run passed
all **8 tests in 0.22 s**. Both review axes have explicit completed verdicts
with no remaining findings. All seven corrected findings have independent fix
commits and journal entries, and D-0213 records class alignment.

`git diff 9ac1f7c4d2559f44761f035357d6d88eab7853a1 --check` was empty. The final
pending files were only the journal and this validation record. The publication
gate checks the committed alignment entry/comment, clean tree and final diff
before pushing `main`. The default API readiness and operator scenario-list
reads both returned HTTP 200; the default demo containers retained their
seven-hour uptime. Every verification project created by the live drivers was
stopped, with its disposable database volume removed.

The browser actions require a presenter; `--auto` is terminal-only. The defense
step is a handoff to the instructor's chosen explanation/change, and the
provider's in-memory evidence remains the existing documented limitation.

# Final demo sequence (#43)

Use the [final-demo cue sheet](../../learning/final-demo.md) for the live
presentation and [docs/workspace-demo.md](../../../docs/workspace-demo.md)
for packaged setup and launch.
Run `python3 _internal/final/ticket52_live.py --run-dir /tmp/clearfolio-52-run`
from the repository root for its integrated verification. That runner exercises
the extracted submission, two signed-in Writers and revision 2 before Apply.
The timed #43 sequence below remains the earlier terminal rehearsal and defense
reserve reference; it does not demonstrate the new same-URL edit flow.

Open `slides.html` locally. It contains exactly three slides; use Page Down to
advance and browser fullscreen for presenting. It needs no network or build.
This entire folder is supporting material, excluded from the submission archive.

The requirement is CP-04/CP-23/CP-33, confirmed in CR-43–CR-48, original course
outline §6.3, PDF p5, opened with `scripts/course_source.py`. These are REQ claims.
The script, pacing and fallback choice are ENG. ADR-0007/0009 and the accepted
review/Apply behavior govern the demonstrations. ADR-0012 replaces the separate
approver role with shared Write: either seeded Writer may draft and review the
other's READY proposal; only the author may Apply after independent approval.
The stable usernames still contain member/approver. The 403 witness is self-review
or non-author Apply, never the former member-versus-approver distinction. Keep
401 invalid-token and group-scoped 404/copy-link evidence in the security checks.

## Prepare before the clock

Run from the repository root with Docker running and the installed test Python
dependencies. Use a new absolute directory outside this checkout each time:

```sh
python3 -m pytest _internal/final/demo/test_rehearsal.py -q
python3 _internal/final/demo/rehearse.py --paced --run-dir /tmp/clearfolio-defense-rehearsal
```

The command prebuilds and starts two unique `cf-recovery-*` projects using
`.env.example`, random published localhost ports and fresh seeded databases.
It overrides both API and provider to `prices-demo-v2` for the workflow. The
crash proof retains `prices-v1` and its existing 10 s call / 40 s idle settings.
Only the disposable workflow uses a 0.25 s call timeout to demonstrate a lost
1 s reply quickly; jitter and three-attempt budgets retain their normal values.
Control credentials stay inside the provider container. `.env` is never read or
edited, and the ordinary project is never restarted. Both projects are stopped
in `finally`, on success or failure; volumes are kept, including disposable ones.

The timing clock starts only after both stacks are ready. Omit `--paced` for a
fast acceptance run; that duration is machine execution time, not presentation
time. The paced run leaves actual narration/inspection time between real commands.
It measures a terminal rehearsal with a defense reserve; it does not claim that
a person spoke or performed the instructor's eventual requested modification.

## Ten-minute schedule

| Time | Present / do | Visible evidence and explanation |
| --- | --- | --- |
| 0:00–1:20 | Three slides, about 25 s each | Product/roles; three layers plus outbox/provider; paid snapshot crash window. Explain review independence and author-only Apply. |
| 1:20–3:20 | Workflow | BUY 1 B in Group 1. Worker initially absent: actual QUEUED response. Start worker, poll its statusUrl to READY. Read comparison, first/last history points and saved full `workflow/comparison.json`. Values are daily decimals, CAD and historical indices. |
| Within workflow | Review and security | Other Writer's awaiting queue; REQUEST_CHANGES; author's actual 409 CHANGES_REQUESTED. Replace that review with APPROVE. Actual non-author POST returns 403 FORBIDDEN; author gets 201 receipt, CAD0, A1/B1, version 1. Either Writer may author; approval must be independent. |
| Within workflow | Replay and logs | Re-send identical scenario bytes/key after Apply: same 202, scenario, Location and admission X-Request-ID. Correlated admission, claim, snapshot/capture and job.ready events use `demo-43-1`. No bearer token is displayed. |
| 3:20–4:30 | Fresh drafts for failures | Independent SELL 1 A drafts remain feasible after Apply. First a keyed snapshot 503, then a lost reply: both reach READY on attempt 2, one capture charge each. Three capture 503s on another draft lead to one confirmed VOIDED hold, zero charges and visible FAILED/PROVIDER_UNAVAILABLE. Assets unchanged throughout. |
| 4:30–5:30 | Protected shared cash | Group 2 has CAD100, no holdings. Two independently authored, approved BUY 8 C proposals each cost CAD80 and are READY at v0. A start barrier fires both real commits: one 201, one 409 STALE_PORTFOLIO. Show CAD20, C8, version 1, one CAD80 ledger row. Winner is nondeterministic. |
| 5:30–6:30 | Post-capture restart | Separate fresh project: provider capture is confirmed while scenario RUNNING, result absent, outbox pending. SIGKILL only worker; restart. Show READY, one result, outbox done, identical provider identity, chargeCount 1 and saved-intent equality. |
| 6:30–7:00 | Limits / handoff | Provider restart loses its evidence; repeated crashed attempts roll back their budget increments. No global exactly-once or completion deadline claim. |
| 7:00–10:00 | Individual defense reserve | Use `defense.md`: explain the indicated code, make the small change if the instructor accepts it, and run its focused check. Instructor chooses the actual change. |

`rehearse.py` executes the real HTTP/SQL observations at those cue offsets. It
fails on wrong outcomes or a paced duration outside 600–720 seconds. Seven live
acceptance groups are workflow/review/replay, correlation, 503 recovery, timeout
recovery, confirmed-void failure, shared-cash race and post-capture recovery.
SQL only reads evidence; it never manufactures a state or advances a retry.

For fuller race coverage, the existing `python3 tests/run_races.py` also runs
the isolated unsafe control and three protected cases on generated test
databases. The rehearsal uses the actual Compose API/worker/provider instead.
Do not run `scripts/check_dod.py` here: its default setup deletes ordinary
project volumes. Do not run `scripts/run_restart.py` during this demo: it targets
the ordinary project's database rather than the disposable worker proof.

## Recovery and fallback

If setup fails, keep `compose.log`, resolve the local environment, and use a new
run directory. If a live phase fails, do not call it a pass or retry blindly with
fresh financial keys. Show the previous recording as a **recorded rehearsal**.
The recording's provider is intentionally never restarted during capture proof.

Every run retains genuine, timestamped terminal output in `session.cast` and a
shorter `capture.cast`, plus full `evidence.jsonl`, comparison and service logs
outside the checkout. The recording contains no fabricated terminal events or
audio. Replay the short fallback with the local player:

```sh
python3 _internal/final/demo/play_recording.py /tmp/clearfolio-defense-rehearsal/capture.cast
```

Open `summary.json` to inspect measured cue times and duration. Keep the run
folder for defense day (copy it outside temporary storage if needed); neither
the recording nor the report is submitted by this ticket. Re-run shortly before
the defense and retain the latest successful recording.

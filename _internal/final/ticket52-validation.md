# Integrated packaged demo and submission check (#52)

Spec: issue #52 under parent #45. Review START:
`0c9e5fd42ba53fd1548f2db74dd0618132a87b14`.

## Scope and preparation

Read AGENTS.md, the class-alignment, fallback, course-sources and issue-tracker
runbooks, issue #32 and its comments, #45, #52, I-0134 and D-0178–D-0180.
The only issue mutation is the required five-line Class alignment comment on
#52. Original outline §6.3 p5 (CR-43–CR-46) and Chapter 11 §§11.3–11.4
pp3–5,15–17 (CR-65/66) were reopened through course_source.py. Source checksum
verification was clean. No new course evidence row was needed.

Successor ADR-0011, ADR-0012 and ADR-0013 already belong to #46, #48 and #49.
Their journal pointers are D-0181, D-0186 and D-0189. They are explicitly
required in the archive regression and linked in the new submitted demo guide.
No additional supersession is introduced by integration. Independent Writer
approval followed by author-only Apply, ADR-0006 freshness and ADR-0009 worker
recovery remain intact.

## Test-first and corrections

The archive regression initially failed because `docs/workspace-demo.md` was
absent from HEAD. The two-Writer browser regression passed against the existing
implementation, then was reused against the archived service. The first full
restricted suite reported 1,002 passed, 1 failed and 67 browser setup errors,
zero skips; macOS blocked Chromium's Mach-port registration. Host execution
resolved that environment failure. Process inventory was also sandbox-denied.
I-0154/I-0155 record both limitations.

The first packaged run passed the provider observations but the supporting
runner looked for FAILED in the READY-only metadata field. Chromium's actual
failure alert was present. Commit 06d7455 checks the correct alert and explicitly
requests a fresh analysis to prove browser recovery (X-0117).

The second packaged run passed the browser workflow, HTTP authorization,
contention, conformance and DoD 1–6. The standalone restart reassigned a host
port configured as 0, so later checks could not reach the previous database URL.
Commit 79399d4 reuses the launcher's free-port helper to configure stable host
ports (I-0157, X-0118). Both unsuccessful projects were stopped in finally.
No failed run is counted as release evidence.

The third run stopped before browser checks on an unexpected first-request
401. Local example-token verification and current host/container UTC checks
passed; no credential change was made. I-0158 retains that observation without
assigning an unproven cause. The next fresh run passed that setup and the
browser/provider/security/contention phases. I-0156 records that the review
CLI's configured default model was unavailable; both review axes were rerun
with a supported model without editing local configuration.

## Owning instructions and boundary

`docs/workspace-demo.md` is the current submitted preparation/launch/rehearsal
guide and README links to it. The earlier timed terminal sequence points to
the new integrated check and clearly identifies its older scope. Learning
milestone editions remain historical material; no generated Word/HTML edition
was silently substituted for the final guide.

`_internal/final/ticket52_live.py` builds an actual committed git archive,
checks service/docs/successor ADR inclusion and excluded support/link rules,
extracts outside the checkout and builds API, worker and provider from those
extracted bytes. Start commands then use `--no-build --pull never`, loopback
bindings and a fresh unique project. Chromium disables external DNS. Demo
passcodes and the session secret are generated only in process memory; provider
and bearer configuration comes from `.env.example`. The ordinary `.env` is not
read or edited. Fault controls stay private to the disposable provider.

The packaged ten-check run uses `--no-compose` only after a clean four-service
start. Compose file, project, env-file and database URL are explicitly scoped
for every nested command, including the standalone PostgreSQL restart. The
normal default DoD setup is never run against the main project. All three
projects (integrated, capture, compensation) stop in their existing finally
blocks; volumes are retained. Recordings, screenshots and raw logs remain in
external run directories. No defense source change, submission or tag is made.

## Independent review

Two separate read-only `codex exec review` processes inspected the complete
START-to-HEAD diff and working-tree changes against #52, AGENTS.md and
docs/agents/course-sources.md. Both exited 0. They ran no tests or containers
and made no edits or GitHub mutations.

Standards: "Zero actionable Standards findings, including baseline smells."
The reviewer checked isolation, archive boundaries, credential handling and
the existing successor ADRs/pointers.

Spec: "Zero actionable Spec findings through HEAD 79399d4, including
working-tree changes; no unrequested scope creep identified." The reviewer
explicitly left release execution evidence pending, because the inspected
second run had failed durability. That pending evidence is recorded below
after successful execution; the review does not certify a failed run.

There are no rejected or unresolved review findings. X-0117 and X-0118 record
the two self-review fixes; D-0198 is the required Class alignment #52 entry.
The readability/documentation pass reviewed the entire diff, current control
selectors, command scoping, source labels, fixture assumptions and public
document links. Runtime service code, contract and frontend are unchanged.

## Successful packaged release evidence

Command: `python3 _internal/final/ticket52_live.py --run-dir /tmp/clearfolio-52-fourth`.
Exit 0; archived revision `79399d4c9c11458050f02f92d0e9c8195337c195`;
archive SHA-256 `33bafe37f9d18f3d3f258c024aa46403d6b0645222a96749e47bebd1867984fa`.
All remaining changes are supporting journal/verification records, excluded
from the archive. Final packaging checks verify the closing revision too.

| Check | Observed result |
| --- | --- |
| Archive boundary | Five guards pass: complete service/frontend/fixtures, submitted docs/contract/successor ADRs, excluded support, resolved document links and excluded references only in comments |
| Clean four-service start | API, PostgreSQL, worker and price provider all healthy on the new loopback project; local prepared images only at startup |
| Chromium workflow | Two isolated contexts sign in, analyze BUY 1 B, request changes, revise to SELL 1 A at the same URL, analyze revision 2, independently approve, confirm author Apply, reload saved receipt and sign out independently |
| Portfolio and charts | CAD200, no holdings, version 1; growth index 100 at every date, rolling daily volatility 0 after 20 returns; paired saved evidence and 61-point synthetic fixture provenance verified |
| Provider failures/recovery | Single 503 and lost reply each recover on processing attempt 2 with one charge; persistent capture failure uses 3 attempts and one confirmed zero-charge void, changes no assets/ledger, renders FAILED and recovers through a fresh browser analysis |
| Authorization | Actual missing-bearer 401, self-review/non-author Apply 403 and cross-group proposal 404; browser profiles remain independent |
| Real Compose contention | Two approved CAD80 trades at v0: one 201, one 409 STALE_PORTFOLIO/currentVersion 1; CAD20, C8, v1, exactly one CAD80 ledger row |
| Old readers | Six actual Compose worker results consumed by the recorded tolerant reader; separate compatibility/metric suite: 17 passed, 0 skipped |
| Correlation/redaction | Admission, job.claimed, provider.call and job.ready share `demo-43-1`; checked service logs contain no configured signing/provider/session secret or generated passcode; sanitized trace retained externally |
| Ten DoD checks | All 10 PASS; 430 marker-selected test executions, 0 skipped; standalone live conformance: 70 exercised, 25 named infrastructure exemptions, 0 untested; PostgreSQL restart durability PASS |
| Worker capture restart | RUNNING/no result/pending outbox before SIGKILL; READY/one saved-intent result/done afterwards, same provider identity and one capture charge; capture proof PASS at 12.952 s |
| Worker compensation restart | Original invalid-data reason and committed phase/budgets survive; FAILED after confirmed same-key void, no result or charge; compensation proof PASS at 14.822 s |
| Teardown | Integrated, capture and compensation disposable projects stopped; main volume never targeted; disposable volumes retained |

The DoD subprocess prints commit `unknown` because a submission has no `.git`;
the outer summary records the exact archive revision and checksum above.
The successful external directory contains `summary.json`, `dod.log`,
`old-readers.log`, `correlation.json`, failure/sign-out screenshots, workflow
evidence/service/Compose logs and capture/compensation proof logs and JSONL.
The failed-alert screenshot was visually inspected: it clearly reports FAILED,
no comparison, disabled Apply and an explicit new-analysis control.

Offline evidence is prepared-image startup with pull/build disabled and
Chromium external DNS disabled, rather than a claim that host Wi-Fi was
physically disconnected. Human speech and instructor-directed defense changes
remain for the owner. Provider evidence is in memory and requires its process
to survive worker recovery. No global exactly-once guarantee is claimed.

## Resumed full-suite and closure

The resumed run retained all three unpushed commits, the journal additions and
this validation record. It posted no second Class alignment comment and made
no other issue mutation. Host process inventory confirmed no leftover ticket
suite, driver or review process before starting the full suite.

`python3 -m pytest` exited 0: **1,071 passed, zero skipped, in 363.40 seconds**
against the real Compose PostgreSQL and host Chromium. This includes both
launcher checks, metric compatibility, the integrated two-Writer rehearsal,
all browser workspace checks and the five archive guards. The complete log is
`/tmp/clearfolio-52-resumed-full-pytest.log`. No browser helper was changed.

Two fresh read-only `codex exec review` axes inspected the complete START diff
and all working-tree changes, including this record and the successful fourth
run's raw evidence. Both exited 0 with zero actionable findings: Spec found
no missing implementation, incorrect behavior or scope creep; Standards found
no documented violation or actionable baseline smell. Their results are
`/tmp/clearfolio-52-resumed-spec.txt` and
`/tmp/clearfolio-52-resumed-standards.txt`. They correctly described the full
suite as still running at review time; its subsequent successful result above
is the closure gate. No new correction was required.

The final readability/documentation pass checked the full diff, command
scoping, submitted links, fixture units and labels. Source checksum verification
and `git diff --check` passed. Remote main still resolved to START before
closure. Only excluded supporting records remain to be committed; the closing
archive is rebuilt from HEAD and compared by entry contents to the successful
rehearsal archive before the one authorized push.

# Present ClearFolio

Use the press-space console to lead the two-Writer demo. The
[runner catalogue](../final/demo/presenter.py) is the source of truth for the
fifteen cues below, their actions, evidence and links. This guide follows code
revision `0bf4ae4`. Reserve the final three minutes of a 10–12 minute slot for
individual defense; this is a rehearsal target, not a measured presentation.

## 1 Prepare before the clock

Read [packaged preparation and private passcodes](../../docs/workspace-demo.md#prepare-online).
Prepare images online and install the host test dependencies. Configure private
passcodes through the launcher's environment; keep credentials out of projected
terminals, command arguments, recordings and logs. Use two independent browser
profiles: A is `g1-member`, B is `g1-approver1`.

The runner and seed helper run from this checkout and are excluded from the
submission. The shipped guide starts from the clean CAD100/A1/version-0 seed.
The presenter starts after seeding at **CAD90, A×1/C×1, version 1**, with one
ledger row. Do not apply another seeded draft during the live walkthrough.

**Do:** prepare the approved presenter project before the talk. These commands
reset only the named demo project. Never reset it during the presentation.

```sh
python3 scripts/demo.py --prepare
python3 scripts/demo.py --project clearfolio-demo --fresh --no-open
python3 _internal/final/demo/seed_demo.py --project clearfolio-demo
python3 _internal/final/demo/presenter.py --project clearfolio-demo
```

> **Expect:** seven real-flow examples: unreviewed draft, changes-requested
> revision 2, approved but unapplied draft, READY, FAILED, committed receipt
> and dead-letter outbox. Seeding refuses an already populated database.

**Open:** the welcome-screen links: workspace at [8387](http://127.0.0.1:8387/),
[Swagger](http://127.0.0.1:8387/docs), [operator view](http://127.0.0.1:8388/),
passcode setup, guide, sequence reserve, slides, defense drill, race harness,
seed helper and runner source. The operator view must already be prepared;
the console does not launch it. Confirm each profile's identity and group.

**Do:** Space advances, `b` goes back, `r` retries and `q` quits. After a
terminal failure, retry with `r` or skip with `s` and disclose the gap.
Completed terminal cues are not rerun just by navigating back. Each cue shows
why it matters, the action, expected evidence and a link. Browser cues wait
for the presenter; they do not operate the browser. Quitting resumes a worker
paused by the console.

> **Expect:** one cue at a time, with browser work performed in the two profiles
> and terminal observations rendered by the console.

## 2 Follow the catalogue

### 1 Three slides

CP-23: product, architecture, hardest problem.

**Do:** Present the three local slides; reserve time for individual defense.

> **Expect:** Explain independent review, outbox and the paid-snapshot crash window.

### 2 Seeded baseline

CP-33: live integration evidence before the walkthrough.

**Do:** Read readiness, Group 1 portfolio, proposals and ledger; inspect the seven seeded examples.

> **Expect:** Before live Apply: CAD90, A×1/C×1, v1, one ledger row.

### 3 Pause worker

CP-23: distinguish admission from completion.

**Do:** Stop only this demo project's worker before A selects Analyze.

> **Expect:** API and provider remain available; worker is stopped.

### 4 A drafts and analyzes

CP-33: admission is a real HTTP 202.

**Do:** In profile A (g1-member), draft BUY 1 C. Open Network Response, then select Analyze proposal.

> **Expect:** 202 supplies scenarioId/statusUrl; the subsequent GET shows QUEUED. Keep the same proposal URL.

### 5 Resume worker

CP-33: integration succeeds off the request path.

**Do:** Start the same worker; return to profile A and wait for READY.

> **Expect:** The same scenario becomes READY without applying a trade.

### 6 Compare saved analysis

CP-23: explain the saved comparison and units.

**Do:** In A, inspect Current/Proposed, charts and Provenance and method.

> **Expect:** Proposed CAD80, A×1/C×2; growth index 100, daily decimal volatility and 20-return rolling window.

The historical paths use synthetic fixed weights. They describe neither realized ledger performance nor a forecast. Inspect **Provenance and method** for CAD, daily decimal volatility and the 20-return warm-up.

### 7 B requests changes; A revises

CP-23: independent review gates Apply.

**Do:** In B (g1-approver1), refresh lists, then Awaiting my review → A's proposal → Request changes with reason. In A refresh, Save revision as SELL 1 A; expand Revision history.

> **Expect:** Same URL, current revision 2, prior BUY terms, saved analysis and review retained.

The workspace supplies `expectedRevision`. For revision 2, API clients must include it in fresh Analyze, Review and Apply bodies. Omission returns REVISION_REQUIRED; an obsolete value returns STALE_REVISION. Editing requires explicit fresh analysis.

### 8 B approves and is refused Apply

CP-23: author-only Apply is the security witness.

**Do:** In A analyze revision 2 to READY. In B refresh, select its READY result, approve, then Apply trade and confirm; inspect Request and result details.

> **Expect:** B's real POST returns 403 FORBIDDEN; no portfolio or ledger change.

### 9 A applies and reloads

CP-33: finish the live workflow.

**Do:** In A refresh, select revision-2 READY, confirm Apply trade, then reload the receipt.

> **Expect:** 201 persisted receipt; CAD190, C×1, v2, two ledger rows. Saved comparison stays at v1.

The remaining C means the final allocation is not all cash; its chart need not be flat. Reload both the persisted receipt and Portfolio.

### 10 Live portfolio and receipts

CP-33: durable evidence follows the browser trade.

**Do:** Read portfolio, ledger and persisted receipts from this live project.

> **Expect:** Compare observed values with the preceding browser cue; auto alone leaves the seed baseline.

### 11 Request correlation

CP-23: follow admission through worker/provider.

**Do:** Read a stored scenario's request ID; show only matching Compose JSON events.

> **Expect:** http.request, job.claimed, provider.call and job.ready share the request ID.

### 12 One snapshot 503 recovers

CP-33: a live failure is handled gracefully.

**Do:** Use a fresh BUY 1 C draft; pause worker, admit, arm one scoped snapshot 503, resume and poll.

> **Expect:** Same scenario reaches READY on attempt 2, one charge; portfolio and ledger unchanged.

### 13 Operator follow-up

CP-23: show where automated recovery ends.

**Do:** Open the operator view and inspect the seeded Needs review case and ordinary FAILED case.

> **Expect:** CAPTURE_UNRESOLVED needs human investigation; provider state is volatile. Never claim global exactly-once.

### 14 Protected shared cash race

CP-23 / DoD 1: concurrent trades cannot oversell.

**Do:** Execute tests/run_races.py against generated disposable databases in this project's PostgreSQL.

> **Expect:** Show both responses, CAD20/C8/v1/one ledger row and harness exit status; unsafe control is test-only.

### 15 Individual defense

CP-23: explain and modify the indicated code.

**Do:** Open the instructor's chosen code. Explain the boundaries; make the requested small change and run its focused check.

> **Expect:** Use the separate practice copy for the prepared exercise; preserve the live demo. No defense is claimed by auto.

## 3 Rehearse, recover and retain evidence

For terminal-only verification against an already seeded project:

```sh
python3 _internal/final/demo/presenter.py --project clearfolio-demo --auto
```

Auto executes terminal actions and prints browser cues. It does not perform the
two-profile workflow or claim a spoken presentation or individual defense.
The live sequence is **BUY 1 C analysis**, then revision **SELL 1 A**; only
the latter is applied. Final Group 1 is **CAD190, C×1, version 2**, two ledger
rows. Auto alone leaves CAD90/A1/C1/v1. Time a presenter-paced pass separately
and retain the elapsed time, revision, browser results and logs outside the checkout.

If QUEUED stalls, inspect the named worker and saved status URL. If review or
Apply is blocked, refresh the identity, current revision, selected READY result
and latest verdict. Do not create another financial command to recover a lost
reply: replay the original key from A or reload the persisted receipt.
Label any fallback as recorded evidence and retain failures for diagnosis.

The console performs no startup, reset, migration or teardown. Never run default
destructive DoD setup against the presenter project. Use a separately named
disposable project for [worker recovery proofs](../../docs/worker-recovery.md)
or grader checks. Preserve presenter volumes. Provider state is volatile;
worker recovery assumes that provider process survives. Do not claim global
exactly-once behavior or a bounded completion deadline.

For the instructor's change, explain the requested code's authorization,
transaction or I/O boundary and failure behavior, then run a focused check.
Use a separate practice copy for the [defense drill](../final/demo/defense.md)
and preserve the live demo.

[Three slides](../final/demo/slides.html), [sequence reserve](../final/demo/sequence.md),
[learning index](README.md), [code walkthrough](code-walkthrough.md).

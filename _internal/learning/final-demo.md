# Present ClearFolio

Rehearse the packaged two-Writer workflow, failure and race. Finish with the instructor’s chosen code change.

**Code revision** `c4d4574`. The successful automated run used `79399d4` with identical exported files. The schedule is a presenter rehearsal target.

| Time | Cue |
| --- | --- |
| 0:00–1:15 | Three slides |
| 1:15–5:20 | QUEUED to READY, comparison, revision, 403 and author Apply |
| 5:20–6:35 | One provider failure and recovery |
| 6:35–7:45 | Protected cash race |
| 7:45–11:00 | Individual explanation, change and focused check |

## 1 Prepare before the clock

### Prepare the extracted package

**Do:** create the archive in a new directory. If the directory exists, choose a new name and use it throughout.

```sh
mkdir /tmp/clearfolio-final-rehearsal
git archive --format=tar --prefix=clearfolio/ c4d4574 \
  -o /tmp/clearfolio-final-rehearsal/clearfolio.tar
tar -xf /tmp/clearfolio-final-rehearsal/clearfolio.tar \
  -C /tmp/clearfolio-final-rehearsal
shasum -a 256 /tmp/clearfolio-final-rehearsal/clearfolio.tar
```

> **Expect:** an extracted `clearfolio/` tree and an archive hash to save with the rehearsal.

**Do:** from extracted `clearfolio/`, prepare images while online. Set the private passcodes as described in the packaged guide, then launch the named project.

```sh
python3 scripts/demo.py --prepare
python3 scripts/demo.py --project clearfolio-demo-final-rehearsal --fresh --no-open
```

> **Expect:** the launcher announces the loopback address (default `http://127.0.0.1:8387/`) and database port (default 55387). `--fresh` resets this project’s database. If you change the port, update the race command.

**Open:** [package setup and passcodes](../../docs/workspace-demo.md#prepare-online). In separate Chromium profiles, sign in as A (`g1-member`) and B (`g1-approver1`). Open **Proposals** in each. Keep credential values off the projected screen and out of recordings.

### Stage the two terminals

**Do:** from the repository root, pause the worker in the named workspace before using Analyze.

```sh
python3 _internal/final/demo/demo_cues.py pause-worker clearfolio-demo-final-rehearsal
```

> **Expect:** the worker container ID, followed by `worker stop complete` for the named project. API, database and provider remain up.

**Do:** in a second repository terminal, stage the failure cue while images can still build.

```sh
python3 _internal/final/demo/demo_cues.py snapshot-503 \
  --package /tmp/clearfolio-final-rehearsal/clearfolio \
  --run-dir /tmp/clearfolio-final-failure
```

> **Expect:** a separate `cf-recovery-*` project, a QUEUED scenario and one armed snapshot 503. Leave it at the Return prompt. This fresh seed retains its A for the failure example.

**Do:** set the race variables in the first terminal. Use the announced port and your rehearsal directory. The script creates its own databases and checks that the demo database stays unchanged.

```sh
DEMO_DB='postgresql://clearfolio:clearfolio@127.0.0.1:55387/clearfolio'
RACE_LOG=/tmp/clearfolio-final-rehearsal/races.log
```

> **Expect:** the timed race cue will display **Protected case 1** and the script’s exit status. The full log will retain the unsafe control, all three protected cases and the API access logs.

**Do:** from the checkout, extract a separate source copy for the defense. Copy in the practice test so the editor is ready before the clock.

```sh
mkdir /tmp/clearfolio-final-rehearsal/defense
tar -xf /tmp/clearfolio-final-rehearsal/clearfolio.tar \
  -C /tmp/clearfolio-final-rehearsal/defense
cp _internal/final/demo/defense_test.py \
  /tmp/clearfolio-final-rehearsal/defense/clearfolio/tests/test_defense_service.py
```

> **Expect:** in the defense copy, `python3 -m pytest tests/test_defense_service.py -q` fails on the missing liveness field. Leave the code edit for the instructor’s change.

**Do:** open the slides, the cue sheet and the editor. Disconnect external networking and verify loopback access.

> **Expect:** both signed-in profiles and the terminal prompts are ready. Start the clock here.

**Open:** the slides from the [learning index](README.html) and the [defense drill](../final/demo/defense.md).

## 2 Show the successful integration and trade

### Slides | 0:00–1:15

**Say:** ClearFolio is a shared paper portfolio. A Writer can draft a trade. Another Writer reviews it. Only the author applies it after independent approval. The Flask API commits the scenario and outbox together. A separate worker calls the provider. The hardest failure is a capture that succeeded before READY was written. The worker recovers using the saved intent and the same provider key while the provider remains alive.

### A drafts and analyzes revision 1 | 1:15–2:30

**Do:** in A, create BUY 1 B. Before selecting **Analyze proposal**, open Chromium's Network panel with recording on. Select the analysis POST and show only its **Response** tab. Then show the following GET to the returned status URL or the workspace QUEUED state. Note the scenario ID.

> **Expect:** the POST is HTTP 202 and supplies `scenarioId` and `statusUrl`. The GET reports QUEUED. The 202 body itself carries no status field.

**Do:** start the same worker from the repository terminal, then return to profile A.

```sh
python3 _internal/final/demo/demo_cues.py resume-worker clearfolio-demo-final-rehearsal
```

> **Expect:** the worker container ID, followed by `worker start complete` for the named project. The workspace polls the same status URL and shows READY. This run has no trade yet.

**Do:** compare Current and Proposed volatility after warm-up. Show **Provenance and method** for the units.

> **Expect:** two paths on the same synthetic dates. Growth is indexed to 100, and volatility is a daily decimal. The rolling series uses 20 returns.

### B requests changes and A edits | 2:30–3:45

**Do:** in B, choose **Awaiting my review**, open A’s proposal and submit **Request changes** with a reason. In A, refresh and **Save revision** with SELL 1 A.

> **Expect:** the request blocks Apply, the proposal stays at the same URL, and the current revision becomes 2. Expand **Revision history** to show the earlier BUY terms, saved analysis and review.

**Curl note** The workspace supplies `expectedRevision`. For revision 2, include `"expectedRevision": 2` in each fresh JSON body sent to the proposal’s `/scenarios` (Analyze), `/reviews` (Review) or `/commit` (Apply) endpoint. A request that reaches the revision check without it returns HTTP 409 `REVISION_REQUIRED`.

### B approves, then attempts Apply | 3:45–4:35

**Do:** in A, analyze revision 2 and wait for READY. In B, refresh the proposal, select the revision-2 READY result if needed, approve it and verify the verdict. From B, choose **Commit proposal** and confirm.

> **Expect:** B’s approval clears B’s prior request. B’s Apply attempt produces a real HTTP 403 `FORBIDDEN`. The author check prevents any trade. Show **Request and result details** or the error panel.

### A applies and reloads the receipt | 4:35–5:20

**Do:** in A, refresh, select the revision-2 READY result, confirm **Commit proposal**, then reload.

> **Expect:** HTTP 201 and a saved receipt after reload. Portfolio shows CAD200, no holdings and version 1. Its all-cash history has growth index 100 and zero rolling volatility after warm-up. The proposal still shows its saved version-0 comparison.

## 3 Show a failure and the race

### Resume the staged failure | 5:20–6:35

**Do:** switch to the staged fault terminal and press Return once. Point out the same scenario ID in the staged and recovered lines.

> **Expect:** one snapshot 503, then READY on processing attempt 2 with one capture charge and unchanged assets. The helper checks these observations and stops only its own project. The output directory holds the evidence.

**Say:** the backoff applies to worker work. The API can still read the Portfolio. The retry uses the same scenario and provider key. The failure example makes no ledger write.

### Show no oversell | 6:35–7:45

**Do:** run this in the terminal with `DEMO_DB` and `RACE_LOG` set. Show both responses, the final state and the race script’s exit status.

```sh
if env CLEARFOLIO_TEST_DATABASE_URL="$DEMO_DB" \
    python3 tests/run_races.py >"$RACE_LOG" 2>&1; then
  RACE_STATUS=0
else
  RACE_STATUS=$?
fi
awk '
  /^Protected case [0-9]+$/ { show = ($NF == 1) }
  show && /^Protected case 1( passed)?$/ { print }
  show && /^Author [0-9]+: HTTP / { print }
  show && /^Final state:/ { print }
' "$RACE_LOG"
printf 'Race exit status: %s\n' "$RACE_STATUS"
```

> **Expect:** `Race exit status: 0`. Both approved proposals want eight C at CAD10 against CAD100 at version 0. One returns HTTP 201, one returns 409 `STALE_PORTFOLIO`. The final state is CAD20, eight C, version 1 and one CAD80 ledger write. Either author can win. If the status is nonzero, inspect the full log at `$RACE_LOG`.

**Say:** the row lock orders the two decisions, and the version check exposes the changed Portfolio to the loser. The script’s unsafe control is test-only evidence of the race being prevented.

## 4 Explain and change the code

### Leave time for the individual defense | 7:45–11:00

**Do:** open the code path the instructor asks about. Explain its input, authorization, transaction or I/O boundary, and failure behavior. Reproduce the behavior with a focused test, edit the smallest relevant layer or contract, then run that test. The [prepared liveness exercise](../final/demo/defense.md#prepared-small-change-identify-the-liveness-service) is one practice option.

> **Expect:** the test shows what the requested edit changed. If time is short, prioritize the code explanation and focused result.

| Likely question | Short answer |
| --- | --- |
| Why show 202 and a separate GET? | The 202 proves admission committed. GET reads the changing status of that admitted scenario. |
| Does a revision cancel an outstanding request? | The same reviewer clears it by approving the current revision. A Portfolio-only refresh leaves approval for unchanged terms in force. |
| Can an older client still read the result? | The verified tolerant milestone reader consumed the fields it already used; a strict old closed schema can reject optional additions. |
| What if capture succeeded just before the worker stopped? | The worker has saved result intent and retries the same capture key. The demonstrated recovery requires the provider process to survive. |

[Walk through the code](code-walkthrough.md)

## 5 Recover and retain evidence

| If this happens | Resume here |
| --- | --- |
| QUEUED does not advance | Check whether the named worker was restarted. Use the saved status URL. |
| Review or Apply controls are unavailable | Recheck the signed-in Writer, current revision, selected READY result and latest review. Refresh rather than drafting another proposal. |
| Apply response is missing | Use **Retry/replay last commit** from the original profile or reload the proposal to read a saved receipt. |
| Live cue fails | Show the recorded evidence for that cue and identify it as recorded. Keep the run logs for diagnosis. |

### Recorded fallback from the packaged run

The packaged run at `79399d4` recorded two sign-ins, review and revision writes, the author’s 201 Apply, a subsequent 200 receipt read and a separate non-author 403. It verified the saved pre-trade comparison, the CAD200 all-cash Portfolio and the one-write race.

Use the [recorded results](../final/ticket52-validation.md#successful-packaged-release-evidence) and [FAILED screen](recorded-failure.png) as fallback evidence. The screen shows the persistent-failure reserve. The older #43 terminal recording predates the same-URL revision workflow. Keep new rehearsal captures outside the checkout.

The Dec 2 terminal rehearsal at `c4d4574` verified the package launch, QUEUED to READY, the snapshot 503 recovery, the races, the two-Writer HTTP flow, receipt reload, the expected defense-test failure and cleanup. UI labels were checked in the frontend source. Chromium interaction, presenter timing and the isolation drill are still pending.

### Finish the rehearsal

**Do:** time one presenter-paced offline pass and record the elapsed time, defense reserve, revision, archive hash and any fallback you used. Inspect the request and receipt results in both browser profiles. For cleanup, list the running containers with the exact workspace project label and stop only those IDs. Leave the ordinary Compose project alone.

```sh
docker ps --filter label=com.docker.compose.project=clearfolio-demo-final-rehearsal
```

> **Expect:** only this rehearsal’s containers appear. Stop the listed IDs with `docker stop`. The separate failure helper stopped its own project. Rehearsal volumes remain available for diagnosis.

<details>
<summary>Course evidence and extended checks</summary>

CP-23 and CP-33 are covered by the slides, successful integration and comparison, authorization refusal, failure recovery, race and live defense. REQ CR-43–CR-48 trace the demo to outline §6.3, PDF p5. CP-11 and CP-32 use the metric-unit example with the bounded compatibility evidence in CR-06. The rehearsal order and exact scenario are engineering choices.

For a deeper run or crash reserve, use the [integrated verification](../final/ticket52-validation.md) and [worker recovery proofs](../../docs/worker-recovery.md). Run the integrated check outside the timed slot. It prepares a fresh extracted package, includes full DoD and separate recovery runs, and tears down its disposable projects.

</details>

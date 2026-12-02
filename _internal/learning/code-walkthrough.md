# Learn the ClearFolio code

Follow one proposal from draft to analysis, independent review and the ledger. Then practice explaining where a change belongs and which test would prove it.

**Code revision** `c4d4574`. The examples use the packaged `prices-demo-v2` fixture and the two-Writer workflow verified in ticket #52. Proposal and scenario IDs are assigned at runtime. The accompanying [final-demo guide](final-demo.md) uses the same trade.

| If you have time for | Start here |
| --- | --- |
| One pass through the system | Follow the proposal through Sections 1–4. |
| One defense exercise | Pick a drill in Section 5. |
| Five minutes of recall | Use the questions in Section 6. |

## 1 Start with the proposal and admit analysis

> **Key idea:** the API commits the scenario and its outbox row together before it returns 202. The worker calls the price provider in a separate process.

### Checkpoint 1 Follow the example

| Moment | Group 1 state |
| --- | --- |
| Before the draft | CAD100, one A, Portfolio version 0 |
| First analysis | Writer A (`g1-member`) drafts BUY 1 B, revision 1. Writer B (`g1-approver1`) requests changes after the analysis is READY. |
| Same proposal, new terms | A changes the terms to SELL 1 A at the same ID and URL. Revision 2 needs its own READY analysis and approval. B approves revision 2. |
| After Apply | A applies revision 2 against Portfolio version 0. The receipt records CAD200, no holdings and Portfolio version 1. |

Both identities have Write permission. Their names come from the seed data. The author and reviewer are determined per proposal. Before Apply, the saved proposal, analysis and reviews describe a possible trade. The ledger and assets still describe the current Portfolio.

**Open:** [Group Write permission](../../docs/adr/0012-shared-group-write-permission.md) and the [two-Writer integration check](../../tests/test_integrated_demo.py#L16).

<details>
<summary>Predict when the shared cash first changes</summary>

Author Apply is the first step that changes assets. Drafting, analysis and review save evidence for the decision.

</details>

**Next:** inspect what Analyze writes before replying.

### Checkpoint 2 Read the 202 response and its status URL

A selects **Analyze** on revision 1. The workspace sends `POST /groups/{g}/proposals/{p}/scenarios`. The route verifies the bearer token, validates any request body and key, and passes the authenticated subject to the service. The service checks membership and proposal visibility before a keyed replay can return a result.

**Open:** [workspace analyze](../../frontend/workspace.js#L1720), [scenario route](../../clearfolio/routes/scenarios.py#L14), [service admission](../../clearfolio/services/proposals.py#L153), and [202 schema](../../contracts/clearfolio-openapi.yaml#L1218).

On a fresh command, the service locks Portfolio then proposal. It checks the expected revision and feasibility using the API's local fixture. It saves the terms, revision, cash, holdings, Portfolio version, expected dates and request ID with the job. One unit of work inserts the QUEUED scenario and its unique outbox event. The 202 body carries `scenarioId` and `statusUrl`. The `Location` header repeats that URL. A GET of the status URL returns the scenario status.

**Open:** [locked admission](../../clearfolio/services/proposals.py#L175), [two inserts](../../clearfolio/db/proposals.py#L197), and [atomic admission test](../../tests/test_async_admission.py#L60).

<details>
<summary>Predict what a second identical POST does</summary>

An exact authorized replay returns the saved 202, the same scenario ID and location, and the original request ID. It adds no second job. If the job has finished, its status URL still returns the current saved result. See [the replay check](../../tests/test_async_admission.py#L19).

</details>

**Next:** follow the committed outbox row to the worker.

## 2 Follow the worker to the saved comparison

### Checkpoint 3 Claim work and validate the data

The worker claims one eligible outbox row with `FOR UPDATE SKIP LOCKED`. It writes RUNNING on a separate connection so a poll can see that state. The outbox lock stays with the current attempt during provider calls. The worker holds no Portfolio or proposal lock during those calls. A short separate transaction later takes a proposal share lock while saving capture intent.

**Open:** [outbox claim and RUNNING](../../clearfolio/db/analysis.py#L30), [worker loop](../../clearfolio/services/analysis.py#L30), [provider adapter](../../clearfolio/integrations/prices.py), and [alignment validation](../../clearfolio/analysis.py#L31).

The provider returns prices, date windows, and a temporary usage hold. Alignment compares exact ordered dates, fixture identity and saved valuation prices. The worker calculates from admission's cash, holdings and terms. It commits the computed result as immutable capture intent before asking the provider to capture. Successful capture publishes READY and marks the outbox done in one transaction. Request and job IDs tie those observations together in logs.

**Open:** [process and capture](../../clearfolio/services/analysis.py#L61), [save intent](../../clearfolio/db/analysis.py#L48), [publish READY](../../clearfolio/db/analysis.py#L96), and [correlation tests](../../tests/test_correlated_logs.py).

<details>
<summary>Predict the result of a missing interior price date</summary>

The comparison requires aligned dates across all securities in the saved window. An incorrect interior date fails even when the provider supplies the expected count and last date. Invalid provider data leads to compensation and a terminal outcome. The ledger stays unchanged. See [worker recovery and alignment](../../docs/async-analysis.md).

</details>

**Next:** open the READY comparison and read its units.

### Checkpoint 4 Explain the comparison in the workspace

The proposal's READY result holds two saved paths for the same synthetic historical dates. **Current** uses the admission-time allocation. **Proposed** applies the hypothetical trade to that allocation before computing risk. Growth starts at index 100. Volatility is a daily decimal. Rolling volatility uses a 20-return window and has a warm-up gap. These fixture paths illustrate risk under fixed allocation weights.

**Open:** [comparison calculation](../../clearfolio/analysis.py#L55), [fixture oracle](../../docs/risk-fixture-oracle.md), and [metricUnits in OpenAPI](../../contracts/clearfolio-openapi.yaml#L1255).

The live Portfolio page uses its own read-only endpoint and current cash and holdings. After the sale, its all-cash history shows growth index 100 and zero rolling volatility after warm-up. Reopening the proposal still shows the saved pre-trade comparison at version 0. The Portfolio history read schedules no worker job or charge.

**Open:** [Portfolio history service](../../clearfolio/services/portfolio.py#L33), [current-allocation decision](../../docs/adr/0015-current-allocation-history.md), and [integrated chart checks](../../tests/test_integrated_demo.py#L51).

<details>
<summary>Predict whether an older reader accepts the new fields</summary>

The API can add optional `metricUnits` in READY comparison views and optional `failure` metadata on FAILED. The recorded tolerant milestone reader still reads its expected fields from actual responses. A validator pinned to the older closed schema can reject the added fields. Old callers that assumed the first poll was READY also need to handle asynchronous timing. See [consumer coverage](../../tests/test_consumer_compatibility.py) and [verified old-reader run](../final/ticket52-validation.md#successful-packaged-release-evidence).

</details>

**Next:** follow what the author edits, what the reviewer approves, and what Apply checks.

## 3 Revise, review and Apply

### Checkpoint 5 Keep the same identity and preserve the earlier evidence

A's substantive edit writes revision 2 under the same proposal ID and URL. Revision 1 keeps its terms, scenario links and review history. A READY result from revision 1 cannot enable review or Apply on revision 2. The new commands include `expectedRevision: 2`. A fresh write with a stale revision gets `409 STALE_REVISION`.

**Open:** [workspace saveRevision](../../frontend/workspace.js#L752), [revise service](../../clearfolio/services/proposals.py#L87), [revision checks](../../clearfolio/services/proposals.py#L372), and [migration 007](../../clearfolio/db/migrations/007_proposal_revisions.sql).

B's change request survives the edit. After a READY result for revision 2, B's approval of revision 2 clears B's own request. A different reviewer can approve but cannot clear B's request. If only the Portfolio moves, approval still counts for the same terms. The author must refresh the analysis to obtain a scenario at the live Portfolio version.

**Open:** [review authorization and write](../../clearfolio/services/proposals.py#L247), [revision decision](../../docs/adr/0013-proposal-revisions-and-review-history.md), and [revision tests](../../tests/test_revisions.py).

<details>
<summary>Predict when an old scenario can be read and used</summary>

The original scenario remains readable as historical evidence. Apply requires a READY result for the current proposal revision at the live Portfolio version. A later worker completion for an older revision changes neither requirement.

</details>

**Next:** follow the author’s successful request into the transaction.

### Checkpoint 6 Trace the successful Apply to the ledger

A's **Apply trade** sends `POST /groups/{g}/proposals/{p}/commit` with a key and the scenario ID, expected revision and expected Portfolio version. The route checks current membership and authorship before parsing the body. The service checks again in the command transaction, then claims or replays the key. On a fresh command, it locks Portfolio then proposal. Under those locks it checks revision, outstanding changes, independent approval, expected version and scenario identity, readiness and freshness. Trade rules recompute feasibility before the write.

**Open:** [workspace commitTarget](../../frontend/workspace.js#L1841), [Apply route](../../clearfolio/routes/proposals.py#L57), [Apply unit of work](../../clearfolio/services/proposals.py#L287), and [locked trade](../../clearfolio/services/proposals.py#L307).

The successful command writes the ledger trade, cash, holdings, new Portfolio version, proposal state and saved outcome in the same transaction. The 201 receipt describes that committed state. Reloading the workspace issues a read of `/receipt`, which retrieves the saved receipt and its scenario via the ledger relation. The read checks current group membership. A POST retry instead goes through command authorization and the exact-byte key check.

**Open:** [trade and state writes](../../clearfolio/db/proposals.py#L163), [key claim and outcome](../../clearfolio/services/keyed_commands.py#L8), [receipt read](../../clearfolio/services/proposals.py#L51), and [workspace loadReceipt](../../frontend/workspace.js#L1955).

<details>
<summary>Predict who can read or replay the saved receipt</summary>

An authorized Writer in the group may read the saved receipt. Only the current author can retry the Apply command and receive a stored 201. Removing membership also removes read and replay access. See [receipt checks](../../tests/test_proposal_receipts.py) and [shared Write checks](../../tests/test_write_permission.py#L83).

</details>

**Next:** isolate the protection that explains each refusal.

## 4 Explain a refusal, a race and a retry

### Checkpoint 7 Stop at the first decisive check

| Witness | Where it stops |
| --- | --- |
| Missing or invalid bearer returns 401 | The route's authentication wrapper verifies the token before protected work begins. |
| B tries to Apply A's proposal and gets 403 | B is a current Writer and can see the proposal. The service refuses a non-author before parsing or replay. Self-review is also forbidden. |
| A Group 2 Writer follows a Group 1 proposal link and gets 404 | The service scopes visibility to current membership and the requested group. |
| Two approved CAD80 trades contend for Group 2's CAD100 | The Portfolio row lock serializes Apply. One gets 201. The waiter sees version 1 and gets 409 `STALE_PORTFOLIO`. CAD20, eight C shares and one CAD80 ledger write remain. |

**Open:** [authentication wrapper](../../clearfolio/routes/auth.py#L11), [service authorization](../../clearfolio/services/proposals.py#L345), [auth and Apply tests](../../tests/test_apply.py), and [protected HTTP races](../../tests/race_harness.py#L77).

| Protection | Failure it addresses |
| --- | --- |
| Portfolio row lock | Two transactions deciding against the same cash or holdings concurrently. |
| Portfolio version | A reviewed scenario that uses assets from before another trade. |
| Proposal revision | A request or approval tied to earlier terms at the same proposal ID. |
| Idempotency key | An exact retry after the caller loses the response. Matching on group, subject, method, path and raw body makes the stored outcome safe to identify. |

<details>
<summary>Predict whether B can replay A’s exact request</summary>

B gets 403. The service checks current authorship before the command can look up a saved outcome.

</details>

**Next:** follow the retry path for a temporary failure at the provider.

### Checkpoint 8 Explain where retry ends

A single temporary snapshot 503 reschedules the same scenario with backoff and jitter. The recorded run reached READY on the second processing attempt with one capture charge and unchanged assets. Processing has a budget of three committed attempts. Compensation has its own budget of three committed void attempts. A confirmed void, expiry or absent hold ends the failed analysis. Unresolved outcomes leave a dead letter for support. The API failure metadata describes the next action when one is available.

If the worker dies after capture, its next attempt uses the saved intent and the same capture key. The recovery proof keeps the provider process alive and verifies one charge and one result. Provider hold and key state live in process memory. Repeated worker crashes before commit can also roll back attempt counts.

**Open:** [compensation and retry](../../clearfolio/services/analysis.py#L89), [outbox recovery decision](../../docs/adr/0009-outbox-worker-and-capture-reconciliation.md), and [crash proof](../../docs/worker-recovery.md).

<details>
<summary>Predict which operation uses a fresh key after a stale conflict</summary>

Replaying the same key and unchanged request returns its saved conflict. Read the current revision and Portfolio state first. Prepare any required fresh analysis, then use a new key for the deliberate new Apply request.

</details>

**Next:** explain or change one of these boundaries in a disposable copy.

## 5 Practice in a disposable source copy

### Drill 1 Add a liveness response field

Make a focused Flask request fail on the missing `service` field. Add optional `service: "clearfolio"` to the served OpenAPI schema and the route response. Keep `status: "live"` and keep liveness independent of PostgreSQL and the provider. Follow the ready-to-run red/green recipe in the [prepared defense drill](../final/demo/defense.md#prepared-small-change-identify-the-liveness-service).

### Drill 2 Tighten who may request analysis

Use the scenario service entry point and existing authorization pattern. Start with an owned draft and a second Writer in the same group. Write a focused HTTP assertion expecting 403 when the other Writer requests analysis. Then add an author check before the key claim and before admission. Keep author admission and exact authorized replay working. Compare an outsider's 404 and an unknown-author draft's existing 409 with the changed Writer case. Update the contract's authorization description and response list in the copy.

**Open:** [scenario authorization tests](../../tests/test_scenarios.py), [shared authorization criteria](../../tests/test_write_permission.py#L83), and [admission entry point](../../clearfolio/services/proposals.py#L153).

The baseline accepts another current Writer’s request. The `g1-approver1` and `g1-approver2` cases in `test_first_poll_matches_oracle_and_includes_audit_fields` express that behavior. Keep those cases as evidence of the rule change when practicing in the copy.

### Drill 3 Change transaction isolation

Run the protected concurrency checks with the current repository setting. In the copy, change the write session's isolation from READ COMMITTED to REPEATABLE READ and rerun the same check. Predict what a lock waiter sees when its snapshot predates the winning update. Record the actual response and the final ledger, then restore READ COMMITTED. The older walkthrough's measured failure counts belong to its milestone revision.

```sh
python3 -m pytest tests/test_races.py::test_protected_race_over_http tests/test_apply_locking.py -q
```

**Open:** [repository boundary](../../clearfolio/db/proposals.py#L20), [race cases](../../tests/test_races.py#L110), and [locking decision](../../docs/adr/0003-portfolio-lock-and-version.md).

## 6 Practice the defense

<details>
<summary>Why does 202 tell us more than “we started a thread”?</summary>

The scenario status resource and the work to run have committed in PostgreSQL. The status URL remains usable across an API restart and the worker can claim a pending row later.

</details>

<details>
<summary>What would a lock alone miss?</summary>

A lock orders concurrent transactions. A version check still needs to reject an analysis produced in an earlier request against older assets.

</details>

<details>
<summary>Which transactions can fill the ledger?</summary>

A successful author Apply writes a ledger entry with the Portfolio and proposal changes. Admission, worker processing, compensation and receipt reads leave the trading ledger unchanged.

</details>

<details>
<summary>What is the hardest provider failure window?</summary>

The provider can capture before the worker commits READY. Durable capture intent plus the same provider key allow recovery when the provider still knows the outcome.

</details>

<details>
<summary>How would you prove a proposed change?</summary>

Name the rule and its owning layer, write a failing check at the HTTP or service boundary, make the smallest contract and code change, run the focused check, and explain which boundary the test covered.

</details>

[Rehearse the timed demo](final-demo.md) · [Glossary](../../GLOSSARY.md)

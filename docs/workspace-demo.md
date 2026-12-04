# Packaged workspace demo

Prepare and run the extracted submission, rather than a working checkout.
The required demonstrations are successful foreign integration, a handled
failure, authorization and concurrency (course outline §6.3, PDF p5).
The two-Writer revision sequence is the project's extension of that path.
<!-- CR-43–CR-46; D-0178; I-0134 -->

## Prepare online

Build the submission archive from the intended committed revision and extract
it into an empty directory outside the checkout. The archive carries the
service, frontend, fixtures, contract, run scripts and submitted documentation.
Supporting notes and agent tooling stay outside it. Record the revision and
archive checksum beside your rehearsal results.
<!-- scripts/package_submission.sh; tests/test_submission_package.py -->

From the extracted `clearfolio` directory, with Docker running:

```sh
python3 scripts/demo.py --prepare
```

This builds both demo images from the extracted source and ensures PostgreSQL
17 is local. Install the pinned host dependencies from `requirements-test.txt`
and Chromium with `python3 -m playwright install chromium` while online if
running browser or verification checks. Normal demo launches require no host
Python packages beyond the standard library and Docker Compose.

Supply `CLEARFOLIO_DEMO_PASSCODES` through your environment manager or a hidden
prompt: a JSON object mapping `g1-member` and `g1-approver1` to private passcodes.
The stable usernames both represent Writers. Do not place credentials in
source, command arguments, history or recordings. The launcher generates
fresh signing and session secrets.

## Launch offline on loopback

Disconnect external networking after preparation. From that same extracted
directory:

```sh
python3 scripts/demo.py --project clearfolio-demo-rehearsal --fresh --no-open
```

Open the announced `http://127.0.0.1:8387/` in two independent Chromium
profiles. Use `--api-port` and `--db-port` if the default ports are occupied.
The launcher uses prepared images with no build or pull. Its separate project
owns its database volume; `--fresh` resets only this named demo project.
Relaunch without `--fresh` to retain state. Neither launch edits `.env` nor
targets the ordinary Compose project's volumes. Swagger, frontend assets and
the synthetic price paths are bundled locally.

## Rehearse two Writers

This shipped guide uses the **clean grader/demo baseline**: Group 1 CAD100,
A×1, version 0, with no presenter examples. The ordinary four-service startup
is in the [README](../README.md#run-the-service); it uses bearer tokens rather
than demo sign-in. The isolated launcher above enables passcode sign-in.

The separately prepared presenter baseline is **CAD90, A×1/C×1, version 1**,
with seven examples and one committed ledger row. For that baseline, draft
**BUY 1 C** (proposed CAD80, A×1/C×2), analyze, request changes, then revise to
**SELL 1 A** and analyze again. Independent approval followed by author Apply
ends at **CAD190, C×1, version 2**, with two ledger rows. Its saved comparison
remains at version 1. These seeded numbers do not describe a fresh extraction.
Presenter tooling is supporting material, outside the submission.

1. Sign in as `g1-member` in profile A and `g1-approver1` in profile B. Check
   each signed-in identity and group. Portfolio starts at CAD100, A1, version 0.
   Inspect the single-series historical chart with the keyboard date slider.
2. In A, open Proposals, choose **New proposal**, and create BUY 1 C. Analyze explicitly; the API returns
   202 and a status URL. The separate worker and provider produce READY.
   Use the chart switch to inspect Current and Proposed growth and rolling volatility before Reviews.
3. In B, select Awaiting my review and follow the proposal link. Request
   changes with a reason. Refresh A: the outstanding request blocks Apply.
4. In A, choose **Edit proposal** and save SELL 1 A. Its ID and URL stay the same,
   revision becomes 2 and analysis is required. Expand earlier revision
   history to show the original terms, scenario and change request.
5. Analyze revision 2. In B, refresh and approve that revision. This clears
   B's outstanding request. A refreshes, confirms Apply trade and receives a
   saved receipt. Reload it: the receipt remains readable.
6. Open Portfolio: CAD200, no shares, version 1. Its current all-cash
   allocation has growth index 100 throughout and daily rolling volatility 0
   after the 20-return warm-up. Earlier rolling dates remain unavailable.
   The proposal retains its saved pre-trade comparison. Sign out A; B remains
   signed in independently.

The chart describes fixed weights from current cash and holdings over the
packaged synthetic `prices-demo-v2` path, not realized account performance or
a forecast. Growth begins at 100; rolling volatility is a daily decimal over
20 returns. See [the methodology](risk-fixture-oracle.md) and
[current-allocation ADR](adr/0015-current-allocation-history.md).

## Safeguards and recovery evidence

Use fresh disposable projects for controlled failures, contention and restart
checks. The ordinary demo launcher does not enable provider fault controls.
Never enable them on a real deployment or delete the ordinary project's volume.

- A persistent provider capture failure must reach visible FAILED with no
  Current/Proposed result and no ledger change. Confirm the hold is VOIDED with
  zero charges, then run a new analysis after recovery. Transient 503 and lost
  reply checks should recover on the same scenario with one capture charge.
- Show 401 for absent/invalid bearer, 403 for self-review or non-author Apply,
  and a group-scoped 404 for a copied cross-group proposal link. Open the
  corresponding **Demo tools** disclosure for the browser denial actions. A username's
  historical member/approver spelling is no longer a permission distinction.
- Race two independently approved BUY 8 C proposals against group 2's CAD100
  at version 0. Expect one 201 and one 409 STALE_PORTFOLIO, CAD20, C8,
  version 1 and exactly one CAD80 ledger effect. The winner can vary.
- Run both [worker-only crash proofs](worker-recovery.md): capture recovery
  publishes exactly the saved result with one charge; compensation recovery
  preserves the original reason and retry budgets. Provider memory must
  survive these worker restarts. Provider restart loses its in-memory proof.

For the complete automated packaged check, the repository's supporting runner
extracts a named revision, checks archive membership and document links,
builds all four services from that archive, and launches without build or pull.
It drives two independent Chromium contexts with external DNS disabled, checks
actual worker/provider results with the old tolerant reader, runs all ten DoD
checks including restart durability, and runs both standalone recovery proofs.
Its logs, screenshots and JSON summary go only to a new external run directory.
<!-- python3 _internal/final/ticket52_live.py --run-dir /tmp/clearfolio-52-run -->

The ten-check runner's `--no-compose` option is used only after the supporting
runner has created the clean disposable stack. `COMPOSE_FILE`,
`COMPOSE_PROJECT_NAME`, `COMPOSE_ENV_FILES` and the test database URL scope
nested Compose/restart commands to that stack with `.env.example` values.
Do not run the default destructive DoD setup against a long-running project.

The accepted successors are [demo-only sign-in](adr/0011-demo-sign-in-and-session-isolation.md),
[shared Write permission](adr/0012-shared-group-write-permission.md) and
[revision-scoped evidence](adr/0013-proposal-revisions-and-review-history.md).
They preserve independent approval followed by author Apply, portfolio
freshness and worker compensation. The integrated rehearsal verifies these
records; it introduces no further policy change.
<!-- D-0181/D-0186/D-0189 are the owning successor journal pointers. -->

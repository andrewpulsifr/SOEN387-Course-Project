# Presenter console (#56)

From the checkout, use the private `CLEARFOLIO_DEMO_PASSCODES` environment
already used by the launcher. Prepare and launch the demo with `scripts/demo.py`,
then run #55's `python3 _internal/final/demo/seed_demo.py` once on the fresh demo.
The seed refuses a populated database. Do not reset a running presentation.

```sh
python3 _internal/final/demo/presenter.py
```

The welcome screen lists all links, including the workspace on 8387, API docs,
operator browser on 8388, slides, cue sheet, sequence, defense drill and passcode
setup hint. Open the workspace in the two existing signed-in Writer profiles.
The current cue sheet supplies the order; D-0206 updates its old BUY 1 B example
to BUY 1 C, followed by revision 2 SELL 1 A. The seeded receipt makes the live
outcome CAD190, C×1, v2 and two ledger entries. It also makes the separately
seeded approved proposal's analysis stale after the live Apply.

Space advances, `b` displays the previous step, `r` reruns the current step and
`q` quits. Going back does not repeat successful terminal commands. A failed
command stays on screen: `r` retries, `s` explicitly skips, `b` goes back and
`q` quits. Skipped failures make the final exit status nonzero. The runner
restores a worker it paused on quit or interruption; do not kill the runner
with SIGKILL. Browser cues are performed by the presenter, never by the runner.
Use the Network panel's Response tab and result details without exposing
Authorization headers, sign-in bodies or private passcodes.

The failure cue creates its own BUY 1 C draft and scenario and injects one
scenario-scoped snapshot 503. Retry within this runner process reuses its keyed
commands and polls the same scenario. It verifies READY on attempt 2, one capture
charge and unchanged complete assets/ledger. The race harness creates and drops
its own databases in the selected project's PostgreSQL; it does not trade in the
demo database. Both responses, final state and exit status are printed.

If installing the fault fails, the admitted scenario stays paused until retry
installs it. Skip or quit restores the worker and leaves the run incomplete.
Retrying an earlier Pause worker also makes the later Resume worker run again.
In the already-open reviewer profile, refresh lists before opening A's new draft.

For a terminal-only dry run on an **already seeded disposable** demo project:

```sh
python3 _internal/final/demo/presenter.py --auto \
  --project clearfolio-demo-rehearsal --api-port 9387 --operator-port 9388
```

The operator port must match the seed command's `--operator-port`; the database
port is discovered from the selected project. All bindings stay on loopback.
Defaults remain 8387/8388 for actual use. `--auto` performs real terminal work
(including the scoped failure and race), labels every browser cue **NOT
PERFORMED**, and stops nonzero at the first command failure. It does not prove
the browser workflow or an individual defense. Rehearse those separately.

The runner uses only the Python standard library; Docker and the existing race
harness's installed dependencies are required for terminal evidence. All files
in this directory remain excluded from the submission archive by `.gitattributes`.

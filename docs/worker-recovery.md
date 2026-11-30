# Worker crash recovery in Compose

Run the proof separately from pytest, from the repository root. Docker Compose,
the Python dependencies and an installed PostgreSQL driver are required. Choose
a new evidence directory outside the checkout:

```sh
python3 scripts/run_worker_recovery.py capture --run-dir /tmp/clearfolio-capture-evidence
```

The command creates its own randomly named `cf-recovery-*` Compose project and
uses development values from `.env.example`, with ephemeral localhost ports.
It does not read or change `.env`. It builds fresh images and starts its own
database, API and provider, then admits a scenario through authenticated HTTP.
Fault controls are enabled only in that project. After authenticated inspection
establishes the provider's committed capture and one charge, while the scenario
is still RUNNING, it sends SIGKILL to only that project's worker and starts it
again. The provider and database stay running across the interruption.

The capture response is delayed 25 seconds **after** the provider effect commits.
The worker call timeout is 10 seconds and its PostgreSQL idle limit is 40 seconds;
the observer polls every 0.1 seconds, plus Docker inspection overhead. The kill
must fit inside the call timeout: the script fails if READY wins the race. It
checks that recovery sends only one replayed capture, returns the exact saved
intent result through HTTP, leaves one result and one completed outbox entry,
and retains exactly one provider charge. All portfolio, holdings and ledger rows
must remain identical. No business state is changed directly through SQL.

Sanitized local evidence (2026-11-30, elapsed times include build and startup):

| Checkpoint | Elapsed | Scenario / result count / outbox | Provider |
| --- | --- | --- | --- |
| Capture before kill | 12.255 s | RUNNING / 0 / pending | CAPTURED, 1 charge |
| Capture recovered | 14.396 s | READY / 1 / done | Same process, CAPTURED, 1 charge |

The recovered HTTP body equalled the previously committed intent result, and the
replacement worker emitted only `captures`. The separate PostgreSQL durability
run passed with demo rows unchanged and API readiness restored. Timings are
observations from this machine, not deadlines.

`evidence.jsonl` records the committed pre-kill and terminal states, elapsed
timings, provider inspection and container identities. The same provider process
identifier, container ID, start time and restart count must survive. Worker start
times must differ. `compose.log` and `services.log` retain raw command and service
output in the external evidence directory; do not commit them. Commands never
print credentials or tokens. On success or failure the script runs project-scoped
`down` without deleting any volumes. The disposable project volume remains; the
main project's containers and data are never stopped or deleted by this proof.

This demonstrates worker-only recovery while the provider keeps its in-memory
holds and keyed outcomes. A provider process restart loses that memory, including
charge evidence; a missing hold after that restart cannot prove no earlier charge.
Uncaptured holds expire by rule after 300 seconds with the example settings.
Captured holds do not expire. A local crash rolls back its attempt increment, so
repeated crashes after capture can exceed three network sends and postpone local
completion indefinitely. This proof establishes recovery from one interruption,
not a bound on completion time or provider durability. See
[ADR-0009](adr/0009-outbox-worker-and-capture-reconciliation.md).

Also run the existing PostgreSQL durability proof separately:

```sh
python3 scripts/run_restart.py
```

That command restarts the existing Compose project's **database** container and
checks saved history, replay and ledger in a disposable database. It does not
delete volumes. Its scope differs from this worker-only proof. Keep its raw output
outside the checkout too. Both commands supplement the full `python3 -m pytest`
suite; pytest never triggers either container restart.

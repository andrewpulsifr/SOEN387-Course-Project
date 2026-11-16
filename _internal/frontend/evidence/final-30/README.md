# Ticket #30 completion report: packaged offline demo

Sanitized: no bearer token, signing secret or Drive path appears here or in the
saved screenshots (the page never renders a token; `assert_no_token_leak`
checks the DOM and browser storage in every browser case).

## Environment

| Item | Value |
| --- | --- |
| Host | macOS 27.2.1 arm64, Python 3.13.5 |
| Browser | Chromium 159.0.8154.6 (Playwright 1.65.2, pytest-playwright 0.10.0, pytest 9.1.1) |
| Docker | Engine 29.8.2 (Docker Desktop), images `clearfolio-demo-api:local`, `postgres:17` |
| Offline rehearsal origin | `http://127.0.0.1:<free port>` discovered by `scripts/demo.py` (run captured here: `http://127.0.0.1:50546`) |
| Ordinary stack | `docker compose` project `soen387_cours_project`, API on 127.0.0.1:8000 |

## Commands run

```
python3 scripts/demo.py --prepare            # online, once (also run by the launcher tests)
python3 -m pytest -m browser --browser chromium -q -s tests/test_demo_launcher.py -k offline \
    --basetemp=<scratch>                     # LA-05..07 offline rehearsal, 1 passed
python3 -m pytest -q                         # full suite: 656 passed before commit; the only
                                             # failure was the HEAD-built package check that
                                             # needed the README fix committed; it passes on HEAD
python3 scripts/check_dod.py                 # clean `docker compose down -v` + `up --build`:
                                             # ten of ten PASS (includes scripts/run_restart.py)
```

## Ten service obligations (check_dod.py, clean Compose start)

All PASS: 1 protected races, 2 unsafe oversell, 3 replay and key reuse, 4 401/403/404, 5 live
conformance (28 exercised, 13 exempt with in-process coverage, 0 untested), 6 risk oracle,
7 migrations from clean plus restart durability, 8 debug off and no stack trace, 9 layering
test and self-test, 10 clean Compose start. Migrations unchanged (001, 002).

## Restart durability (standalone, real DB container restart)

`scripts/run_restart.py` saved a BUY 1 B history scenario on prices-demo-v2, committed it
(group 1 version 1), then saved SELL 1 A, removed its history with SQL (a legacy snapshot) and
committed it (version 2). After `docker compose restart db` and a service on the default
prices-v1 fixture, both scenarios read back equal to their JSON before (history final index
102.03675505890408 / 104.12526543335815, rolling 0.007113086078511442 / 0.00546074659880651,
within 1e-12 of the literals); the legacy one still has no history. Demo seed rows unchanged.

## Control inventory

Every row in `docs/control-inventory.md` (SW-01..09, WS-01..17, PR-01..16, SC-01..16,
HC-01..07, CM-01..15, TT-01..12, LA-01..07) is executed by a `browser`-marked test listed in
`EXECUTED_ROWS`; `tests/test_control_inventory.py` fails on a missing or extra row. All passed in
the full run. New this ticket:

| Row | Result |
| --- | --- |
| LA-05 | Launch with prepared images: zero Docker image events (pull/build/tag), image ids unchanged, API and DB bound to 127.0.0.1 only, image `/app/frontend` byte-equal to the checkout and without tests/scripts/docs/.env/working notes; bootstrap `no-store`, expiry exactly one hour after launch, non-loopback Host 404 |
| LA-06 | Chromium with every host name unresolvable (`https://example.com/` -> `ERR_NAME_NOT_RESOLVED`): empty state, create BUY 1 B, analyze (charts/table/readout equal the stored JSON and the literals), member commit 403, tab B SELL 1 A receipt (CAD 200.00, v1), tab A stale 409 with the kept-evidence label, Analyze again, commit (CAD 100.00, v2, B 1); Swagger UI from bundled assets; 0 external requests, 0 failed requests |
| LA-07 | Relaunch recreates the API container with new tokens; the first scenario reads back equal to its JSON and the stored row |

## Numerical checks

Covered by HC-01/HC-05 and SW-09 (BUY 1 B, BUY 1 A, SELL 1 A against the ticket literals within
1e-12; display rounding asserted separately), LA-06 (BUY 1 B again on the launched image), DoD 6
(original-fixture oracle). 61 dated points 2026-09-01..2026-10-31, 20 unavailable rolling
positions, 41 rolling estimates, first 2026-09-21, base 100, SELL 1 A exactly 100/0/0/0, BUY 1 A
doubles Current's mean and both volatilities, Current beats BUY 1 B on 25 return dates.

## Console and network (offline rehearsal, the run's `evidence.json`)

- Planned error demonstrations: `403 (FORBIDDEN)` (member commit) and `409 (CONFLICT)` (stale
  approval). Unexpected console errors: none. External requests: none. Failed requests: none.
- 43 responses, all same-origin: page assets, bootstrap, portfolio/proposal/scenario reads,
  POST 201/202, commit 403/201/409/201, `/docs` with its bundled CSS/JS and `/openapi.yaml`.

## Screenshots inspected

The test writes 01-empty, 02-review-charts, 03-error-403, 04-receipt and 05-stale-recovery,
each desktop (1280) and narrow (390), with `evidence.json`, into its pytest temporary folder on
every run (pass `--basetemp` to keep them); they are not committed. Inspected from this run: review tables and both charts (Current solid Pine,
Proposed dashed Copper, direct labels, rolling gap before 2026-09-21), readout 102.04/104.13 and
0.007113/0.005461; receipt with SELL 1 A flat at 100 and a true-zero rolling line; empty state with
Commit disabled and "No commit attempted in Group 1 from this tab."; narrow views stack in one
column with no horizontal scrolling (asserted).

## Boundary and package

`tests/test_frontend_boundary.py`: workspace files only in `frontend/`; no SQL, signing, roots,
variance or external URL in frontend scripts; role used only as a label; sessionStorage holds no
token; backend imports no outbound network client; workspace route serves only `/`,
`/frontend/...` and `/demo/bootstrap`; ordinary Compose never enables demo mode.
`tests/test_submission_package.py` (export-ignored) builds the zip from HEAD with the package
script's command: runtime UI, demo, fixtures, migrations and Swagger assets inside; working
notes, agent files and tooling outside; every backticked path or link in a submitted doc resolves
inside the zip, and excluded names appear only in HTML comments.

## Limits and rejected review findings

- Container egress was not cut: Docker internal networks do not publish the loopback port (probe
  recorded as journal issue I-0069). Offline is shown at the image, browser and source levels.
- The curl fallback (`scripts/demo_curl.sh`) is unchanged and packaged; it was not re-executed in
  this run (the command needs interactive approval here). Race and unsafe-control evidence ran in
  DoD 1 and 2.
- Rejected: the 1.1 s sleep before the Docker events window (deliberate guard; `--until` in the
  past returns immediately); exact `.role` counts (a deliberate sentinel against permission
  rules creeping into the client); SQL-stripped legacy rows (the same model earlier tickets use;
  no pre-history code path exists to run).

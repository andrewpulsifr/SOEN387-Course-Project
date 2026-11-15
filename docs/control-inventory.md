# Browser control inventory

Every browser control used as acceptance proof, and every control a ticket
adds to the client, is listed here and executed in real Chromium by a
`browser`-marked pytest case: the click goes to the real Flask routes in a
separate live process, backed by a disposable PostgreSQL database. Swagger UI
offers more controls than the baseline rows below; only the rows listed are
claimed as executed.

Course basis: Ch. 2 §2.8 (check the running service against its published
contract) and Ch. 5 §5.5 (test at the public boundary the client sees),
extended from HTTP clients to real browser controls plus an SQL readback.
A row is proof only when its test asserts the visible result, the actual HTTP
response and the persisted effect. A page title, a static screenshot, a
placeholder or a click whose outcome is not checked does not count.

Run the rows with `python3 -m pytest -m browser --browser chromium`. The
unfiltered `python3 -m pytest` runs them too. Missing Playwright packages or a
missing Chromium fail the run; browser rows are never skipped.

## Columns

| Column | Meaning |
| --- | --- |
| ID | Stable row id. Tests map each id to the case that executes it (`EXECUTED_ROWS`). |
| Prerequisites | Data and page state before the action. |
| Action | The real control the browser operates. |
| Control states | Enabled, disabled, loading and recovery states asserted. A state the control does not have is not listed (the baseline Swagger controls have no disabled state, and the local read finishes with no observable loading state). |
| Visible result | What the page shows afterwards. |
| HTTP outcome | Request sent and response status and schema, or "none". |
| Persisted effect | Database state read back with SQL afterwards. |

## Baseline: Swagger UI at `/docs`

Seed: group 1 at CAD100.00, one A, version 0, empty ledger. Identity `g1-member`,
token minted in test memory only. Executed by
`tests/test_browser_swagger.py::test_swagger_controls_read_the_seeded_portfolio_without_changing_it`.

| ID | Prerequisites | Action | Control states | Visible result | HTTP outcome | Persisted effect |
| --- | --- | --- | --- | --- | --- | --- |
| SW-01 | `/docs` loaded from `/openapi.yaml` | Click the `GET /groups/{g}/portfolio` summary | Operation collapsed (no **Try it out**), then expanded; **Try it out** enabled | Operation body with parameters and the declared 200, 401, 404, 500 and 503 responses | none | none |
| SW-02 | SW-01 | Click **Try it out** | `g` input becomes editable; **Execute** appears | Editable parameter form | none | none |
| SW-03 | SW-02, `g` empty | Click **Execute** | `g` marked invalid ("Required field is not provided") | Validation mark on `g` | none: no request is sent | none |
| SW-04 | SW-03, not authorized (expected error demo) | Type `1` in `g`, click **Execute** | Invalid mark cleared (recovery from SW-03) | Server response code 401 and the error body | `GET /groups/1/portfolio` 401 `UNAUTHORIZED`, valid `Error` schema | none |
| SW-05 | SW-04 | Click **Authorize**, enter the token, click **Authorize** (Apply credentials), then **Close** | Dialog open, then "Authorized" with **Logout**, then closed | Dialog shows the value masked as `******` | none | none; the token is not in `localStorage` or `sessionStorage` |
| SW-06 | SW-05 | Click **Execute** | Response replaces the 401 | Code 200 and body `{"groupId":1,"cashCad":"100.00","holdings":[{"securityId":"A","quantity":1}],"version":0}`, equal to the SQL readback | `GET /groups/1/portfolio` with the bearer header, 200, valid `Portfolio` schema | Cash, holdings, version and ledger rows unchanged |

The same case also checks the console and network: every request goes to the
page's own origin, none fails, and the only console error is Chromium's log of
the planned 401 in SW-04. Its screenshot masks the curl block, the one place
Swagger UI renders the token, after asserting the token appears nowhere else.

## Scenario history through Swagger UI

Seed as above; the live service runs with `PRICE_FIXTURE=prices-demo-v2`.
Identity `g1-member`, authorized through the SW-05 dialog first. Executed by
`tests/test_browser_scenario.py::test_swagger_creates_and_reads_a_saved_historical_scenario`.
These are existing Swagger UI controls; this slice adds no workspace controls.

| ID | Prerequisites | Action | Control states | Visible result | HTTP outcome | Persisted effect |
| --- | --- | --- | --- | --- | --- | --- |
| SW-07 | Authorized; no proposals | Expand `POST /groups/{g}/proposals`, **Try it out**, `g`=1, body `{"side":"BUY","securityId":"B","quantity":1}`, **Execute** | **Try it out** enabled, then **Execute** visible | Code 201 and the drafted proposal body | `POST /groups/1/proposals` 201, valid `Proposal` schema | One DRAFT proposal row BUY 1 B |
| SW-08 | SW-07 | Expand `POST /groups/{g}/proposals/{p}/scenarios`, **Try it out**, `g`=1, `p`=the new id, **Execute** | **Try it out** enabled, then **Execute** visible | Code 202 with `scenarioId` and `statusUrl` | 202, valid `ScenarioAccepted` schema, `Location` equals `statusUrl` | One READY scenario row at version 0 whose stored results hold a 61-point history |
| SW-09 | SW-08 | Expand `GET /groups/{g}/scenarios/{s}`, **Try it out**, `g`=1, `s`=the new id, **Execute** | **Try it out** enabled, then **Execute** visible | Code 200 and the scenario with `history` | 200, valid `Scenario` schema; body equals the stored JSON; final growth, rolling and summary values match the ticket's independent literals within 1e-12 | Portfolio (CAD100.00, version 0) and ledger unchanged |

## Extending the inventory

Each later workspace ticket that adds a button, form, selector, link,
disclosure or chart interaction:

1. Adds one row per control and state, with a new prefix per surface (for
   example `WS-` for the workspace), filling every column. Use "none" when a
   column does not apply; never leave it blank.
2. Covers disabled, loading and recovery states, not only the successful click.
   Put expected error demonstrations in their own rows, marked as such.
3. Executes the row in a `browser`-marked test through real controls, real HTTP
   routes and a disposable seeded database, asserting the visible result, the
   captured response (status and contract schema) and an SQL readback of the
   persisted effect.
4. Adds the id to that test module's `EXECUTED_ROWS` and the module to
   `BROWSER_MODULES` in `tests/test_control_inventory.py`, which fails when a
   row has no executing browser test, or a test claims an id that is not in
   this file. Label each row's steps in the test with its id, so a reviewer can
   match every cell to an assertion.
5. Keeps tokens out of storage, logs, screenshots and reports, as the baseline does.

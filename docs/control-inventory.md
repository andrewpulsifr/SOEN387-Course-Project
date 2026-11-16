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
These are existing Swagger UI controls; that slice added no workspace controls.

| ID | Prerequisites | Action | Control states | Visible result | HTTP outcome | Persisted effect |
| --- | --- | --- | --- | --- | --- | --- |
| SW-07 | Authorized; no proposals | Expand `POST /groups/{g}/proposals`, **Try it out**, `g`=1, body `{"side":"BUY","securityId":"B","quantity":1}`, **Execute** | **Try it out** enabled, then **Execute** visible | Code 201 and the drafted proposal body | `POST /groups/1/proposals` 201, valid `Proposal` schema | One DRAFT proposal row BUY 1 B |
| SW-08 | SW-07 | Expand `POST /groups/{g}/proposals/{p}/scenarios`, **Try it out**, `g`=1, `p`=the new id, **Execute** | **Try it out** enabled, then **Execute** visible | Code 202 with `scenarioId` and `statusUrl` | 202, valid `ScenarioAccepted` schema, `Location` equals `statusUrl` | One READY scenario row at version 0 whose stored results hold a 61-point history |
| SW-09 | SW-08 | Expand `GET /groups/{g}/scenarios/{s}`, **Try it out**, `g`=1, `s`=the new id, **Execute** | **Try it out** enabled, then **Execute** visible | Code 200 and the scenario with `history` | 200, valid `Scenario` schema; body equals the stored JSON; final growth, rolling and summary values match the ticket's independent literals within 1e-12 | Portfolio (CAD100.00, version 0) and ledger unchanged |

## Workspace at `/`: context, portfolio and details

Seed as above (Group 1 CAD100.00, one A, version 0; Group 2 CAD100.00, no
holdings, version 0). The live service runs with explicit demo mode and
`PRICE_FIXTURE=prices-demo-v2`; tokens are the ones it prepared at startup and
stay in page memory. Rows WS-01 to WS-08 run in order in
`tests/test_browser_workspace.py::test_selectors_refresh_and_details_show_real_verdicts`;
WS-09 and WS-10 in `::test_tabs_keep_their_own_context_and_late_responses_never_render`;
WS-11 and WS-12 in `::test_expired_credentials_explain_recovery_and_narrow_layout_stacks`;
WS-13 in `::test_ordinary_startup_keeps_demo_mode_off`; WS-14 to WS-17 in
`::test_failure_states_clear_the_view_and_recover`, which uses targeted
response control only for states a healthy service cannot produce. Every visible portfolio
is compared with an SQL readback of the same group.

| ID | Prerequisites | Action | Control states | Visible result | HTTP outcome | Persisted effect |
| --- | --- | --- | --- | --- | --- | --- |
| WS-01 | New tab, demo mode on | Open `/` | Group selector `Group 1`, Profile selector `g1-member`; Profile lists Unauthenticated plus the eight seeded subjects | ClearFolio masthead; Group 1 portfolio CAD 100.00, version 0, holdings A 1; credential expiry time and relaunch instructions | `GET /demo/bootstrap` 200 (no-store); `GET /groups/1/portfolio` 200 with a bearer header, valid `Portfolio` schema | none |
| WS-02 | WS-01; an approver commits SELL 1 A through the API | Click **Refresh portfolio** (response held, then released) | Button disabled, section `aria-busy`, "Loading Group 1 as g1-member…", old values cleared; then enabled again | CAD 200.00, version 1, "No holdings. This group holds cash only." | `GET /groups/1/portfolio` 200 | Read only; the SQL readback equals the display (one ledger row from the API commit) |
| WS-03 | WS-02 (expected error demo) | Choose Group 2 in the group selector | Profile stays `g1-member` (independent selectors) | "404 NOT_FOUND: not visible to g1-member"; previous portfolio cleared | `GET /groups/2/portfolio` 404 `NOT_FOUND`, valid `Error` schema | none |
| WS-04 | WS-03 | Choose `g2-member` in the profile selector | Group stays `Group 2`; error cleared (recovery) | Group 2 CAD 100.00, version 0, explicit no-holdings line | `GET /groups/2/portfolio` 200 | none |
| WS-05 | WS-04 (expected error demo) | Choose Unauthenticated | Portfolio cleared | "401 UNAUTHORIZED: no identity" with an explanation | `GET /groups/2/portfolio` 401 `UNAUTHORIZED`, no `Authorization` header sent | none |
| WS-06 | WS-05 | Choose each seeded profile with its own group | Each choice re-fetches; outsiders' views cleared | Members and approvers see their group's SQL-matching portfolio; `g1-outsider` and `g2-outsider` see the 404 explanation | 200 for the six members and approvers, 404 `NOT_FOUND` for both outsiders | none |
| WS-07 | WS-06 (last result g2-outsider 404) | Click **Refresh portfolio**, then the **Request and result details** disclosure (open, then close) | Disclosure closed, open, closed | `GET /groups/2/portfolio`, identity g2-outsider, "Bearer token sent (value hidden)", status 404, the response's `X-Request-ID`, the error body; no token text | `GET /groups/2/portfolio` 404 | none |
| WS-08 | WS-07 | Click **API docs** | Opens a new tab | Swagger UI at `/docs` with the portfolio operation | `GET /docs` 200 | none |
| WS-09 | Two tabs at `/` | In tab B choose Group 2 and `g2-approver1`, reload tab B; reload tab A | Each tab keeps its own selections after reload | Tab B: Group 2 CAD 100.00, no holdings; tab A: Group 1 member, CAD 100.00, A 1 | `GET /groups/2/portfolio` 200 (B), `GET /groups/1/portfolio` 200 (A) | none; no token in DOM or browser storage |
| WS-10 | Tab A as g1-member; then a second tab whose `AbortController` cannot cancel | In each tab: click **Refresh portfolio** with the Group 1 response held; choose Group 2, then `g2-member`; release the held response | Loading Group 1 shown, then superseded | Only the Group 2 result is shown (CAD 100.00, no holdings); details name `GET /groups/2/portfolio` | Tab A: the obsolete read is aborted. Second tab: the Group 1 200 (holding A 1) is delivered and ignored by the context-generation guard. `GET /groups/2/portfolio` 404 then 200 in both | none |
| WS-11 | `/` loaded, browser clock installed | Advance the browser clock past the launch's token expiry | Credentials section switches to its expired state | "Demo credentials expired at …. Rerun python3 scripts/demo.py (your demo data is kept) and reload this page" | none | none |
| WS-12 | WS-11 | Press Tab to reach a selector; resize to 390 px wide | Selector shows a 3 px solid Pine focus outline | Masthead, selectors and sheet stack in one column; no horizontal scrolling; refresh, docs link and disclosure stay within the width | none | none |
| WS-13 | Service started without demo mode | Open `/` | Profile offers only Unauthenticated | "Demo mode is off …" and the 401 explanation | `GET /demo/bootstrap` 404; `GET /groups/1/portfolio` 401 | none |
| WS-14 | WS-01 state; the portfolio request is made to fail in the network (targeted control) | Click **Refresh portfolio**, then remove the fault and click it again | Button enabled again after the failure; recovery on the second click | "No response" with a retry hint and the view cleared; details status "no response"; then the SQL-matching portfolio | none, then `GET /groups/1/portfolio` 200 | none |
| WS-15 | WS-14; a 200 with a body that is not a `Portfolio` (targeted control) | Click **Refresh portfolio**, then recover as in WS-14 | As WS-14 | "Invalid response"; nothing from the body is rendered; then the real portfolio | Fulfilled 200 (invalid), then real 200 | none |
| WS-16 | WS-15; a contract-valid 503 `SERVICE_UNAVAILABLE` (targeted control) | Click **Refresh portfolio**, then recover as in WS-14 | As WS-14 | "503 SERVICE_UNAVAILABLE: service unavailable" with the view cleared; then the real portfolio | Fulfilled 503 with a valid `Error` body, then real 200 | none |
| WS-17 | `/demo/bootstrap` made to fail in the network (targeted control) | Reload; remove the fault; reload | Profile offers only Unauthenticated, then all nine choices | "The demo profiles could not be loaded (network error)…" with the real 401; then the expiry notice and g1-member portfolio | `GET /groups/1/portfolio` 401, then bootstrap 200 and portfolio 200 | none |

## Demo launcher: `python3 scripts/demo.py`

A disposable `clearfolio-demo-test-*` project on free ports, removed with its
volume afterwards. The demo image is built from the checkout first with
`--prepare`. Executed in order by
`tests/test_demo_launcher.py::test_launcher_preserves_refreshes_and_resets_only_its_own_project`.
The ordinary project's container ids and start times, database rows and
`.env` bytes are compared before and after.

| ID | Prerequisites | Action | Control states | Visible result | HTTP outcome | Persisted effect |
| --- | --- | --- | --- | --- | --- | --- |
| LA-01 | Images prepared | Run `--fresh --no-open` with port overrides; open the announced origin | Exit 0, "ClearFolio demo ready at http://127.0.0.1:<api-port>/" | g1-member, Group 1 CAD 100.00, version 0, A 1; after an API commit of SELL 1 A and **Refresh portfolio**, CAD 200.00 | Bootstrap 200 with the eight subjects; no token in launcher output | Demo database seeded, then CAD200.00 version 1 and one ledger row |
| LA-02 | LA-01, the tab still open (expected error demo, then recovery) | Run again without `--fresh`; click **Refresh portfolio**; reload | Same origin; new launch id and new tokens | "401 UNAUTHORIZED: credential rejected" with the relaunch-and-reload instruction, view cleared; after reload CAD 200.00, version 1, no holdings | 401 with the previous launch's token, then 200 | Demo rows unchanged by the relaunch |
| LA-03 | LA-02 | Run with `--fresh`; reload | "Fresh start: deleting only the <project> project's containers and volume." | CAD 100.00, version 0, A 1 | 200 | Demo database back to the seed: no proposals or ledger rows |
| LA-04 | LA-03, another program listening on the chosen API port (expected error demo) | Run with that `--api-port` | Exit 1 | "Port conflict: …" on stderr; no "ready at" line | none | none |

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

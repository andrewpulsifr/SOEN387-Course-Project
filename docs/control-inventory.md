# Browser control inventory

## Shared Write permission (#48)

Executed in both author/reviewer directions by
`tests/test_browser_reviews.py::test_two_writers_author_review_and_apply_in_independent_profiles`.
Seeded usernames remain stable; all drafting members now hold Write (ADR-0012).
The demo retains actionable denial controls so its 403 witness is observable.

| ID | Setup | Action | Visible result | HTTP / persistence |
| --- | --- | --- | --- | --- |
| WR-01 | Independent signed-in Writer profile, either seeded identity | Create and analyze BUY 1 B, then open Demo tools in Reviews and attempt self-review (expected denial) | Write label; saved READY analysis; author guidance; 403 | Proposal POST 201, scenario POST 202 and saved READY GET; review POST 403 |
| WR-02 | WR-01, second signed-in Writer profile | Open Awaiting my review, follow link and approve; open Demo tools in Apply and attempt non-author Apply (expected denial); author refreshes, Applies and refreshes Portfolio | Review guidance, APPROVED, empty queue, author-only Apply guidance, 403, receipt, CAD 0.00/version 1 with A 1 and B 1 | Review POST 200, non-author Apply 403, author Apply 201, refreshed Portfolio GET; exactly one ledger row |

## Workspace pages and detail navigation (#47)

Executed by `tests/test_browser_navigation.py` with Chromium, real PostgreSQL,
the API and provider-backed worker. **New proposal** opens a dedicated form.
**Cancel** returns to the selected queue, whose filter survives reload and Back.
Proposal detail has a link back to that queue. Lookup, remembered IDs, and
request-group selection are in **Demo tools**.

| ID | Setup | Action | Visible result | HTTP / persistence |
| --- | --- | --- | --- | --- |
| NV-01 | Signed-in seeded member, no proposals | Follow Portfolio and Proposals; choose each filter; create a draft; follow its row; reload | Distinct URLs, default My proposals, counts and empty states; linked terms, author and DRAFT state; creation opens the same reloadable detail URL | Existing portfolio/list/detail GETs and proposal POST 201; protected data is reread on reload |
| NV-02 | NV-01 proposal link, independent browser context | Enter copied link, sign in as another group's member, reload | 404 explanation; no target terms, author, scenario or raw response data | Real group-scoped detail GET 404 on entry and reload |
| NV-03 | New proposal with READY saved history | Inspect detail; render the same saved Current values as one series; use keyboard and pointer at narrow width | Terms and next action, then analysis table and historical comparison, then Reviews and Apply; shared Growth index/Rolling volatility inspector works with one or two series without overflow | Scenario 202/status GETs and worker/provider processing; chart only formats saved values |

Keyboard order follows Scenario analysis, chart metric and date inspection,
method and data disclosures, Reviews, and Apply. **Saved analyses** holds the
saved-analysis selector and refresh. Use **Edit proposal** to reveal revision
fields and **Apply request and replay** for the last attempt. An unknown outcome
puts **Retry/replay last commit** directly in Apply.

The older rows below use **Commit proposal** to name the **Apply trade** button.
For the expected self-review and non-author Apply denials, open the **Demo
tools** disclosure in the corresponding section. It sends the same request
through the service and displays the same 403. The stale Apply disclosure also
keeps that refusal demonstrable from its saved scenario.

## Proposal lists and verdicts (#37)

Executed by `tests/test_browser_reviews.py::test_lists_older_ready_latest_failure_and_reviews_across_tabs`
against a real API, PostgreSQL, worker and controlled price provider. No response
is fabricated: malformed provider prices produce the newer FAILED result.

| ID | Setup | Action | Visible result | HTTP / persistence |
| --- | --- | --- | --- | --- |
| RV-01 | Member draft with an older READY and newer FAILED analysis | Open workspace; choose approver in another tab | My proposals shows author, BUY 1 B and latest FAILED; reviewer queue shows the eligible draft | Filtered collection GETs return 200 under each tab's identity |
| RV-02 | RV-01 | Open from queue; choose older READY analysis | READY comparison opens; latest FAILED stays visible in proposal summary | Proposal and saved scenario GETs return 200 |
| RV-03 | RV-02 | Request changes with a reason, then approve with a reason; refresh author's lists | Latest verdict and reason replace the earlier one; proposal leaves reviewer's queue and author sees APPROVED | Keyed review POSTs return 200; persisted proposal GET returns latest reviews |
| RV-04 | RV-03 | Sign in as outsider, then sign out | Lists, proposal, comparison and reasons clear; author profile keeps its identity | Outsider reads 404; sign-out 204 and sign-in screen |
| RV-05 | Saved proposal response in Request details; another real successful read held | Remove current membership and refresh lists, with the author filter denied, returning a controlled 503, or still pending; deliver the earlier 200 | Protected views and raw details clear immediately and stay cleared; either filter's denial wins without waiting for its sibling | Real awaiting-list 404; held proposal 200 ignored after access loss; executed by `test_list_denial_clears_details_and_invalidates_earlier_success` |
| RV-06 | Loaded author list; current membership removed with the new proposal form open | Submit the draft | Both lists and protected portfolio clear; details contain only the refusal | Real draft POST 404; executed by `test_draft_denial_clears_loaded_proposal_lists` |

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
| WS-01 | New browser profile, demo mode on | Open `/`, sign in as g1-member with configured passcode | Sign-in closes; one signed-in account and Group 1 shown | Portfolio CAD 100.00, version 0, A 1; session expiry and Sign out | Session POST 204; single-account bootstrap 200 no-store; bearer portfolio GET 200 | Expiring HttpOnly cookie only; bearer in page memory |
| WS-02 | WS-01; the author applies SELL 1 A through the API after independent approval | Click **Refresh portfolio** (response held, then released) | Button disabled, section `aria-busy`, "Loading Group 1 as g1-member…", old values cleared; then enabled again | CAD 200.00, version 1, "No holdings. This group holds cash only." | `GET /groups/1/portfolio` 200 | Read only; the SQL readback equals the display (one ledger row from the API commit) |
| WS-03 | WS-02 (expected error demo) | Choose Group 2 in the group selector | Profile stays `g1-member` (independent selectors) | "404 NOT_FOUND: not visible to g1-member"; previous portfolio cleared | `GET /groups/2/portfolio` 404 `NOT_FOUND`, valid `Error` schema | none |
| WS-04 | WS-03 | Sign out, sign in as g2-member | Home group becomes Group 2 | Group 2 CAD 100.00, version 0, no holdings | Credential check 204, portfolio 200 | Session replaced |
| WS-05 | WS-04 | Sign out; read portfolio over HTTP without bearer | Workspace closes; sign-in shown | Protected values hidden | Session DELETE 204; direct portfolio GET 401 | This profile's cookie cleared |
| WS-06 | WS-05 | Choose each seeded profile with its own group | Each choice re-fetches; outsiders' views cleared | Members and approvers see their group's SQL-matching portfolio; `g1-outsider` and `g2-outsider` see the 404 explanation | 200 for the six members and approvers, 404 `NOT_FOUND` for both outsiders | none |
| WS-07 | WS-06 (last result g2-outsider 404) | Click **Refresh portfolio**, then the **Request and result details** disclosure (open, then close) | Disclosure closed, open, closed | `GET /groups/2/portfolio`, identity g2-outsider, "Bearer token sent (value hidden)", status 404, the response's `X-Request-ID`, the error body; no token text | `GET /groups/2/portfolio` 404 | none |
| WS-08 | WS-07 | Click **API docs** | Opens a new tab | Swagger UI at `/docs` with the portfolio operation | `GET /docs` 200 | none |
| WS-09 | Two independent browser profiles | Sign in as g1-member and g2-approver1; reload both | Each profile keeps its account | Group 1 A 1 and Group 2 no holdings | Each own-group portfolio 200 | Separate host-only cookies; no bearer in storage |
| WS-10 | Tab A as g1-member; then a second tab whose `AbortController` cannot cancel | In each tab: click **Refresh portfolio** with the Group 1 response held; choose Group 2, then `g2-member`; release the held response | Loading Group 1 shown, then superseded | Only the Group 2 result is shown (CAD 100.00, no holdings); details name `GET /groups/2/portfolio` | Tab A: the obsolete read is aborted. Second tab: the Group 1 200 (holding A 1) is delivered and ignored by the context-generation guard. `GET /groups/2/portfolio` 404 then 200 in both | none |
| WS-11 | Signed-in workspace, browser clock installed | Advance beyond session expiry | Workspace closes, sign-in reappears | Session expired. Sign in again. | none | In-memory bearer discarded |
| WS-12 | WS-11 | Focus username, Tab to passcode; resize to 390 px | Passcode receives focus | Sign-in fields and docs link fit; no horizontal scroll | none | none |
| WS-13 | Ordinary service, demo mode off | Open `/` | Workspace and sign-in form hidden | Demo mode is off; ordinary bearer instructions | Bootstrap 404 | none |
| WS-14 | WS-01 state; the portfolio request is made to fail in the network (targeted control) | Click **Refresh portfolio**, then remove the fault and click it again | Button enabled again after the failure; recovery on the second click | "No response" with a retry hint and the view cleared; details status "no response"; then the SQL-matching portfolio | none, then `GET /groups/1/portfolio` 200 | none |
| WS-15 | WS-14; a 200 with a body that is not a `Portfolio` (targeted control) | Click **Refresh portfolio**, then recover as in WS-14 | As WS-14 | "Invalid response"; nothing from the body is rendered; then the real portfolio | Fulfilled 200 (invalid), then real 200 | none |
| WS-16 | WS-15; a contract-valid 503 `SERVICE_UNAVAILABLE` (targeted control) | Click **Refresh portfolio**, then recover as in WS-14 | As WS-14 | "503 SERVICE_UNAVAILABLE: service unavailable" with the view cleared; then the real portfolio | Fulfilled 503 with a valid `Error` body, then real 200 | none |
| WS-17 | Bootstrap network fault | Reload; remove fault; reload | Workspace remains closed on fault, then opens with own account | Session load error, then portfolio and expiry | Aborted bootstrap, then bootstrap and portfolio 200 | none |

## Workspace at `/`: drafting and reopening proposals

Seed and service as for the WS rows. The **Proposals** section has the draft
form (Side, Security, Quantity, **Create proposal**), the **Proposal ID**
field with **Open**, the **Opened in this tab** selector and **Refresh
proposal**. The selector lists the IDs this tab created or opened in the
current group (kept in the tab's `sessionStorage`); they are lookup
candidates only, and every choice is read again from the service as the
current profile. Rows PR-01 to PR-08 run in order in
`tests/test_browser_proposals.py::test_create_open_select_and_refresh_saved_proposals`;
PR-09 to PR-12 in `::test_create_in_flight_interrupted_and_late_responses`,
which holds or drops responses only for states a healthy service cannot
produce on demand; PR-13 to PR-16 in
`::test_details_keyboard_and_narrow_layout_for_proposals`. After every draft
the SQL readback shows both groups' cash, holdings, version and ledger count
unchanged.

| ID | Prerequisites | Action | Control states | Visible result | HTTP outcome | Persisted effect |
| --- | --- | --- | --- | --- | --- | --- |
| PR-01 | New tab as g1-member, no proposals | Click **Create proposal** with the prefilled values | Side `BUY`, Security `B`, Quantity `1`; **Refresh proposal** disabled until a proposal is active; selector shows "None opened in Group 1" | Saved proposal ID, BUY, B, 1, DRAFT, drafted at portfolio version 0; "No cash or shares were reserved"; "Latest analysis: none requested yet"; the ID is listed and selected | `POST /groups/1/proposals` 201 with body `{"side":"BUY","securityId":"B","quantity":1}` and a bearer header, valid `Proposal` schema; no proposal read before | One DRAFT row BUY 1 B at draft version 0; portfolios and ledger unchanged |
| PR-02 | PR-01 | Choose SELL and A, quantity 1, click **Create proposal** | As PR-01 | The second saved proposal; both IDs listed | `POST /groups/1/proposals` 201, valid `Proposal` | A second DRAFT row SELL 1 A; portfolios and ledger unchanged |
| PR-03 | PR-02 (expected error demo) | Enter each bad quantity (empty, `0`, `000`, `-2`, `1.5`, `2.0`, `abc`, `1e3`, ` 2`, `07`, `9007199254740993`) and click **Create proposal**; then pick a side and security the page does not offer (planted `Z` options) | Field marked `aria-invalid` and focused, typed value kept; errors clear once valid values are chosen | A field message naming the problem (missing, zero, negative, fractional not rounded, not digits, leading zeros, too large to send exactly; "Choose BUY or SELL" / "Choose security A, B or C") | none sent from the page; the service still answers a direct zero-quantity draft with 400 `INVALID_REQUEST` | No proposal row added |
| PR-04 | PR-03 | Choose the first ID in **Opened in this tab** | Re-reads on every choice | First proposal's saved terms, equal to the SQL row | `GET /groups/1/proposals/{p}` 200, valid `Proposal` | none |
| PR-05 | PR-04; choose the SELL draft; a member requests a scenario through the API | Click **Refresh proposal** (response held, then released); the author applies it through the API after independent approval; click **Refresh proposal** and **Refresh portfolio** | Button disabled, section `aria-busy`, "Refreshing proposal … as g1-member", view cleared; then enabled | State DRAFT with "Latest analysis: READY (scenario …, at portfolio version 0). The proposal stays DRAFT until its author applies it after approval."; analysis does not approve or change proposal state (review controls are covered by RV rows); after the commit COMMITTED, drafted at version 0, while the live portfolio shows version 1 | `GET /groups/1/proposals/{p}` 200 twice | Read only (the commit came from the API: portfolio version 1, one ledger row) |
| PR-06 | PR-05; a second tab | In tab B create BUY 2 C; in tab A type its ID in **Proposal ID** and click **Open** | Tab A's list gains the ID and selects it; tab B's list holds only its own ID | Tab A shows BUY 2 C, DRAFT, drafted at version 1 | `POST` 201 in tab B; `GET /groups/1/proposals/{p}` 200 in tab A | One DRAFT row BUY 2 C at draft version 1; portfolios unchanged by the draft |
| PR-07 | PR-06 (expected error demo) | Enter an empty, `0`, `abc`, `2.5` or `-3` ID and click **Open** | Field marked `aria-invalid` | "Enter a proposal ID: digits only, 1 or more"; the shown proposal stays | none | none |
| PR-08 | PR-07 | Sign in as outsider, sign out, sign in as author; then g2-member opens Group 1 and unknown IDs | Each identity change clears protected views; lookup IDs grant nothing | Outsider and cross-group 404; sign-out closes workspace; author can recover | Credential-checked sessions; protected GETs 404 or 200 | none |
| PR-09 | New tab (create response held) | Click **Create proposal**; while it is held click it again, press Enter in Quantity and submit the form by script; release | Button disabled, `aria-busy`, "Creating BUY 1 B in Group 1 as g1-member…"; **Open**, **Opened in this tab** and **Refresh proposal** also disabled; all enabled after the response | The one saved proposal | Exactly one `POST /groups/1/proposals`, 201 | Exactly one row; portfolios unchanged |
| PR-10 | PR-09; the service answers the next create but the response is dropped (targeted control) | Quantity 3, click **Create proposal**; then type the saved ID in **Proposal ID** and click **Open** | Button enabled again; no automatic retry | "No response: the proposal may have been created", saying the page does not retry and how to open by ID; details status "no response"; then the saved BUY 3 B | One `POST` that reached the service with no response delivered; then `GET` 200 | The draft row exists (BUY 3 B); portfolios unchanged |
| PR-11 | PR-10 (create response held) | Quantity 4, click **Create proposal**; choose Group 2 and g2-member; release | **Create proposal** stays disabled until the held POST settles | Nothing from the late create: no saved terms, no error, not listed in Group 2 or Group 1 | `POST /groups/1/proposals` 201 delivered late and ignored | The row exists (BUY 4 B); portfolios unchanged |
| PR-12 | Guarded browser profile, two remembered IDs | Hold old selection success; select another; release. Hold outsider denial; sign in as member; release | Newer selection/session keeps its view | No obsolete denial replaces the new account's saved terms | Late 200 and 404 delivered and ignored | none |
| PR-13 | New tab | Tab from **Refresh portfolio** to Side and on to Quantity, type 2, press Enter; then resize to 390 px wide | 3 px solid Pine focus outline; Enter submits the form | Saved BUY 2 B; at 390 px the draft fields and lookup stack in one column with no horizontal scrolling | `POST /groups/1/proposals` 201 | One DRAFT row BUY 2 B; portfolios unchanged |
| PR-14 | PR-13 | Open the **Request and result details** disclosure | Disclosure open | `POST /groups/1/proposals`, request body `{"side":"BUY","securityId":"B","quantity":2}`, "Bearer token sent (value hidden)", status 201, the `X-Request-ID`, the response body; no token text | none beyond PR-13 | none |
| PR-15 | PR-14 | Sign in as outsider with reads held; create a proposal | Request details clear on identity change; Create enabled after refusal | Outsider 404 with no protected terms | GET portfolio/proposal and POST draft 404 | No new proposal; portfolio unchanged |
| PR-16 | PR-15, back as g1-member; the create answers a contract-valid 503 `SERVICE_UNAVAILABLE` (targeted control) | Click **Create proposal** | **Create proposal** enabled again; no automatic retry | "503 SERVICE_UNAVAILABLE: the proposal may have been created", saying the page does not retry and how to open by ID | Fulfilled 503 with a valid `Error` body | none |
| PR-17 | Preserved unknown-author SELL 2 A draft; independent form edited to BUY 19 C | Open by ID, change profile to g1-approver2, click **Copy to my draft**; reopen original as outsider | Copy offered only while the visible legacy draft is open; hidden after the owned copy or refused read | Author "Unknown (legacy)" on original; a new DRAFT with SELL 2 A and author g1-approver2; outsider sees 404 | GET original 200; keyed POST draft 201 with saved terms and current token; outsider GET 404 | Original unchanged, one new owned draft without analyses; cash, shares, version and ledger unchanged |

## Workspace at `/`: analyzing and reviewing saved scenarios

Seed and service as for the WS rows. The **Scenario analysis** section has
**Analyze proposal** (labelled **Analyze again** once the proposal has an
analysis), the **Saved analyses of this proposal** selector, **Refresh
analyses** and the **Provenance and method** disclosure. The selector is filled
from the opened proposal's own read (`scenarios`, newest first, the latest
marked); every choice reads that scenario's `statusUrl` again. Analyze follows
the `Location` of its own 202, which equals its `statusUrl`. Rows SC-01 to
SC-06 run in order in
`tests/test_browser_analysis.py::test_analyze_follows_its_own_202_and_reviews_the_saved_snapshot`;
SC-07 to SC-12 in `::test_infeasible_committed_legacy_and_invalid_results`;
SC-13 to SC-15 in `::test_interrupted_analyze_access_changes_and_late_responses`;
SC-16 in `::test_analysis_keyboard_details_and_narrow_layout`. Every shown
review is compared cell by cell with the scenario response, its contract
schema and the stored `scenarios.results` JSON read back with SQL; CAD cells
must equal the saved strings and decimal cells keep the exact saved number in
`data-value` while showing six places.

| ID | Prerequisites | Action | Control states | Visible result | HTTP outcome | Persisted effect |
| --- | --- | --- | --- | --- | --- | --- |
| SC-01 | New tab as g1-member; a DRAFT BUY 1 B created with **Create proposal**; the Analyze POST is held, really answered, and a second scenario is requested through the API before the 202 is delivered | Click **Analyze proposal**; release | Before: **Analyze proposal** enabled, selector disabled with "No analyses saved yet"; after: **Analyze again**, selector enabled | The returned scenario's review (title, READY, analyzed version 0, Current/Proposed tables); its ID selected although the API scenario is `latestScenario`; both listed, the API one marked latest; mean and volatility equal #23's independent literals within 1e-12 | `POST /groups/1/proposals/{p}/scenarios` 202, valid `ScenarioAccepted`, `Location` equals `statusUrl`; one `GET` of exactly that URL, 200, valid `Scenario`; the proposal re-read whose `latestScenario` is the other ID | Two READY scenario rows; the shown one equals its stored JSON; portfolio CAD 100.00 version 0 and ledger unchanged; proposal DRAFT |
| SC-02 | SC-01 while the POST is held | Click **Analyze proposal** again (forced) and by script; after the API scenario exists, click **Refresh proposal** | Button disabled and labelled "Analyzing…", section `aria-busy`, "Analyzing proposal … (BUY 1 B) as g1-member…"; selector and **Refresh analyses** disabled; still "Analyzing…" after the re-read | Nothing new; the re-read selects no scenario and does not supersede the held Analyze | Exactly one `POST`; `GET` proposal 200 whose `latestScenario` is the API one; no scenario read | Exactly one scenario from the page |
| SC-03 | SC-01; the author applies a SELL 1 A proposal through the API after independent approval | Click **Refresh portfolio**, then **Refresh proposal**, then **Refresh proposal** with the read dropped (targeted control), then **Refresh analyses** | Freshness switches to its "differs" style | Proposal state DRAFT, drafted at 0, analyzed 0, live version 0 then 1; "is not approval … stays DRAFT"; the freshness line names both versions, the load time and that the service may have changed since; the same saved tables throughout, including after the proposal's "No response" | `GET` portfolio 200; `GET` proposal 200 with no scenario read; a dropped proposal read; then `GET` proposal 200 and `GET` of the selected `statusUrl` 200 | Read only (portfolio version 1 from the API commit) |
| SC-04 | SC-03 | Choose the other scenario in the selector, then the first again | Selector enabled; section `aria-busy` while each read runs | Each scenario's own saved review | `GET` of each summary's `statusUrl` 200 | none |
| SC-05 | SC-04 | Click **Analyze again** | As SC-02 while in flight | A new review at analyzed version 1 (cash only), equal to the live version last loaded; four selector entries | `POST` 202; `GET` of its `Location` 200; proposal re-read 200 | A third READY row at version 1; portfolio unchanged by analysis |
| SC-06 | SC-05 | Open, then close **Provenance and method** | Disclosure closed, open, closed | Scenario and status URL, proposal, valuation date, historical window, "60 daily returns", units, prices-demo-v2, calculation version and the history method; "Historical comparison saved with this analysis: 61 dated points from 2026-09-01 to 2026-10-31." | none | none |
| SC-07 | New tab (expected error demos) | Create BUY 1000 B and click **Analyze proposal**; create SELL 2 A and click it | **Analyze proposal** enabled again; selector "No analyses saved yet" | "409 INSUFFICIENT_CASH: this draft cannot be analyzed" / "409 INSUFFICIENT_SHARES: …", saying no scenario was saved and the draft is unchanged; no tables; proposal still DRAFT | `POST` 409 with the code, valid `Error` schema | No scenario rows for either draft; proposals DRAFT; portfolio unchanged |
| SC-08 | SC-07; BUY 1 B analyzed, then committed by an approver through the API (expected error demo for the 409) | Click **Analyze proposal** (page still shows DRAFT); click **Refresh proposal**; choose the scenario | After the refresh **Analyze** disabled and the selector enabled | "409 PROPOSAL_ALREADY_COMMITTED: the proposal is already committed" with tables cleared; then COMMITTED, "a new analysis is not offered"; the saved review with "This analysis stays readable as history" | `POST` 409 `PROPOSAL_ALREADY_COMMITTED`; `GET` proposal 200; `GET` scenario 200 | No scenario added; proposal COMMITTED |
| SC-09 | SC-08; SELL 1 A analyzed; its stored history removed with SQL (a real legacy row) | Click **Refresh analyses**; open the disclosure; the author applies with that scenario through the API after independent approval | **Analyze again** stays enabled; no error | Valid tables; "Historical chart unavailable: this older analysis was saved before history was recorded. Its tables and provenance remain valid."; method "None saved …" | `GET` proposal 200; `GET` scenario 200 with no `history`, valid `Scenario`; commit 201 | Legacy row unchanged by reading; the commit succeeds (no new restriction) |
| SC-10 | SC-09 analyzed again; the scenario response's history altered to break the contract (targeted control) | Click **Refresh analyses** | **Analyze again**, the selector and **Refresh analyses** stay enabled for recovery (SC-12) | "Invalid response"; the previous review cleared | Fulfilled 200 with malformed history (fails the contract) | none |
| SC-11 | SC-10; legacy scenario selected and shown; a contract-valid FAILED scenario body (targeted control) | Choose the analyzed scenario | **Analyze again**, the selector and **Refresh analyses** stay enabled | "Scenario … is FAILED: no results to compare"; the legacy review cleared | Fulfilled 200, valid `Scenario` with null results | none |
| SC-12 | SC-11 (targeted control) | Click **Refresh analyses** with the read dropped, then with a contract 503, then with no fault | Enabled after each failure | "No response" (details status "no response"), then "503 SERVICE_UNAVAILABLE: service unavailable", each with the tables cleared; then the saved review | none, fulfilled 503 valid `Error`, then 200 | none |
| SC-13 | New tab, DRAFT BUY 1 B; the service answers the Analyze but its response is dropped (targeted control) | Click **Analyze proposal**; click **Refresh analyses**; choose the new ID | **Analyze proposal** enabled again; no automatic retry | "No response: an analysis may have been saved", saying the page does not retry and to select Refresh analyses; then the ID listed and its review | One `POST` that reached the service; `GET` proposal and scenario 200 | The scenario row exists; portfolio unchanged |
| SC-14 | SC-13 analyzed again | Sign in as outsider, sign out, sign in as author; revoke author membership, select old scenario, refresh; restore membership | Views clear on denial/logout; fresh authorized read recovers | Outsider and revoked-member 404; logout shows sign-in; restored author sees latest result | Credential check; proposal/scenario GETs 404 or 200; sign-out 204 | Membership restored; no portfolio write |
| SC-15 | SC-14; held Analyze; guarded browser profile | Change request group during Analyze; deliver late. Hold scenario selection, supersede it; then hold read across sign-out | Old reads cannot restore protected views | New selection wins; signed-out workspace remains closed | Late 202 and scenario 200s ignored | Scenario saved; portfolio unchanged |
| SC-16 | New tab, DRAFT BUY 1 B | Focus **Analyze proposal**, Tab away and Shift+Tab back, press Enter; Tab to the selector, **Refresh analyses**, the history date slider and data table disclosure (HC rows) and the provenance disclosure, press Enter; open **Request and result details**; resize to 390 px | 3 px solid Pine focus outline; Enter analyzes and opens the disclosure | The saved review; details "Bearer token sent (value hidden)" with no token; at 390 px the controls and both position tables stack in one column with no horizontal scrolling | `POST` 202; `GET` scenario 200 equal to the stored JSON | One READY scenario row |

## Workspace at `/`: comparing saved growth and rolling risk

Seed and service as for the WS rows. A READY scenario with a saved `history`
shows, inside its review, the **Historical comparison** block: the stated
assumptions, a legend, the **Inspect a date** slider with its readout, the
growth chart (index from 100) and the rolling-risk chart (sample daily
volatility over 20 observations), each a clickable SVG, and the **Data table:
every saved date** disclosure. Both charts and the table are drawn in the same
task as the scenario tables, from the response only; the page computes no
return, weight, growth or volatility. Rows HC-01 to HC-04 run in order in
`tests/test_browser_history.py::test_buy_b_charts_inspector_and_table_show_the_saved_history`;
HC-05 in `::test_buy_a_and_sell_a_histories_switch_without_stale_plots`; HC-06
in `::test_legacy_invalid_inaccessible_and_late_reads_clear_the_plots`; HC-07
in `::test_history_keyboard_order_and_narrow_layout`. Every plotted vertex is
compared with the position computed from the response (within 1e-4 drawing
units), every table cell and readout keeps the exact saved number in
`data-value`, and the response equals the stored `scenarios.results` JSON read
back with SQL and ticket #27's independent literals (within 1e-12).

| ID | Prerequisites | Action | Control states | Visible result | HTTP outcome | Persisted effect |
| --- | --- | --- | --- | --- | --- | --- |
| HC-01 | New tab as g1-member; DRAFT BUY 1 B created with **Create proposal** | Click **Analyze proposal** | Slider enabled at the last date (2026-10-31); data table closed | Growth and rolling charts with Current solid Pine and Proposed dashed Copper, direct labels "Current"/"Proposed", one value axis each (growth contains both series, volatility from 0); rolling gap before 2026-09-21; assumptions (synthetic, weekends, fixed valuation-date weights, daily rebalanced, fractional, no costs, not a forecast or guarantee); readout final index 102.04/104.13 and rolling 0.007113/0.005461 | `POST` 202; `GET` scenario 200, valid `Scenario`, equal to the stored JSON; 61 points, 41 rolling values per series; literals within 1e-12; Current beats BUY 1 B on 25 return dates | One READY scenario row; portfolio unchanged |
| HC-02 | HC-01 | Focus **Inspect a date**; press Home, ArrowRight ×19, ArrowRight, ArrowLeft, End | 3 px solid Pine focus outline; `aria-valuetext` is the date | 2026-09-01 at 100.00 with both rolling values "unavailable (fewer than 20 returns)"; 2026-09-20 still unavailable; 2026-09-21 the first saved rolling values; both chart cursors move together; domains and lines unchanged | none | none |
| HC-03 | HC-02 | Click the growth chart near date 30, the rolling chart near dates 5 and 40; drag the slider thumb to the start; click the slider's end | Slider follows each pointer choice | The readout and both cursors show the nearest saved date (2026-10-01, 2026-09-06 unavailable, 2026-10-11, then 2026-09-01 and 2026-10-31); domains and lines unchanged | none | none |
| HC-04 | HC-03 | Open, then close **Data table: every saved date** | Disclosure closed, open, closed | 61 rows of date, growth (2 places) and rolling volatility (6 places) for Current and Proposed; "unavailable" for the first 20 rolling cells, then the saved values | none | none |
| HC-05 | New tab; DRAFT BUY 1 A and SELL 1 A created and analyzed in turn; then the scenario read of the BUY 1 A proposal held (targeted control) | Click **Analyze proposal** for each; choose the BUY 1 A proposal in **Opened in this tab** and release the read; choose SELL 1 A; click **Analyze again**; choose the earlier scenario | While the read is held the review and both plots are cleared; the slider moves with Home/ArrowRight/ArrowLeft/End | BUY 1 A: final 103.49, mean and both volatilities twice Current's; SELL 1 A: Proposed growth flat at 100.00 and rolling "unavailable" through 2026-09-20 then a real 0.000000 drawn on the zero axis; each switch shows only the chosen scenario's history | `POST` 202 and `GET` scenario 200 for each, equal to the stored JSON and the literals; the held `GET` 200 released | Three READY rows plus the re-analysis; portfolio unchanged |
| HC-06 | New tab; BUY 1 B analyzed twice; the second row's history removed with SQL (expected error demos and targeted controls) | Click **Refresh analyses**; choose the first scenario; refresh with a malformed history (a negative rolling value; a gap after the warm-up; a value inside it), then a contract-valid FAILED body; recover; choose g1-outsider, then g1-member; in a tab whose `AbortController` cannot cancel, hold the history read and choose the legacy scenario, then hold it again and choose Group 2; the author applies the legacy scenario through the API after independent approval | **Analyze again** stays enabled for the legacy result | "Historical chart unavailable: …" with the tables kept and no plot; "Invalid response" and "Scenario … is FAILED: no results to compare" with plots cleared; 404 clears the plots and the list; the late history 200s never restore a plot | `GET` scenario 200 without `history` (valid `Scenario`); fulfilled 200 malformed (fails the contract) and FAILED (valid); `GET` proposal 404; late 200s ignored; commit 201 | Legacy row commit-eligible: portfolio version 1 after the API commit |
| HC-07 | New tab; BUY 1 B analyzed | Tab from **Refresh analyses** to the slider, press PageDown; Tab to the data table disclosure, press Enter; Tab to **Provenance and method**; resize to 390 px; press Home on the slider | Focus order slider → data table → provenance | The readout shows the saved date chosen; at 390 px the slider stacks above the readout and the charts stack, all within the width with no horizontal scrolling; the geometry is unchanged | none beyond the analysis | none |

## Workspace at `/`: committing and replaying exact requests

Seed and service as for the WS rows (prices A and B CAD100.00, C CAD10.00).
The **Commit** section states that an approver is required, names the
proposal, the shown READY scenario and the portfolio version that scenario
analyzed (the `expectedVersion` sent), and has **Commit proposal** and
**Retry/replay last commit**. Each Commit click freezes one attempt (group,
method, path, serialized body and a fresh `Idempotency-Key`) before sending;
the tab keeps the last attempt per group in page memory and shows it. Retry/replay
resends exactly that attempt with the current profile's token. Rows CM-01 to
CM-07 run in order in
`tests/test_browser_commit.py::test_member_refusal_commit_receipt_and_exact_replay`;
CM-08 and CM-09 in `::test_outcome_unknown_after_a_real_commit_and_exact_replay`;
CM-10 to CM-14 in `::test_stale_conflict_stored_failure_legacy_commit_and_late_response`;
CM-15 in `::test_commit_keyboard_details_and_narrow_layout`. Every receipt is
compared with the response, its contract schema and an SQL readback of the
ledger, portfolio, proposal state and stored idempotency outcome; every
refusal and replay is checked to leave those unchanged.

| ID | Prerequisites | Action | Control states | Visible result | HTTP outcome | Persisted effect |
| --- | --- | --- | --- | --- | --- | --- |
| CM-01 | New tab; g1-approver1 authors BUY 2 C, analyzes it and receives independent approval; switch to non-author g1-member with the page's controls | none (inspect the commit area before and after Analyze) | **Commit proposal** disabled with no proposal and with no READY analysis, enabled after Analyze; **Retry/replay last commit** disabled with "No commit attempted in Group 1 from this tab." | "Author required."; the proposal, scenario and expectedVersion 0 that will be sent; the note that a portfolio refresh does not change them | none from the commit controls | No ledger rows or stored outcomes |
| CM-02 | CM-01 (expected error demo) | Click **Commit proposal** as g1-member | **Commit proposal** and **Retry/replay** enabled afterwards | "403 FORBIDDEN: author required … the key was not used"; the frozen attempt (path, body, key) listed; no receipt | `POST /groups/1/proposals/{p}/commit` 403 `FORBIDDEN`, valid `Error`; body `{"scenarioId":…,"expectedVersion":0}` with a `commit-` key | Nothing changed; no stored outcome (key unbound) |
| CM-03 | CM-02; choose g1-approver1; the commit response held, then released | Click **Commit proposal**; while held click both controls (forced) and by script | Outcome cleared on the profile change, attempt kept; in flight "Committing…", both controls and **Analyze** disabled, section `aria-busy`, status names the scenario and version; afterwards **Commit proposal** disabled (COMMITTED) and **Retry/replay** enabled | Receipt: transaction, proposal, version 1, CAD 80.00, A 1 and C 2, "Saved outcome … with key …"; live portfolio and proposal re-read (COMMITTED); the saved analysis stays readable | Exactly one new `POST` with a fresh key and the same body bytes as CM-02; 201, valid `CommitResult`; then `GET` portfolio and proposal 200 | One ledger row BUY 2 C at version 1; cash 8000 cents; proposal COMMITTED; one stored 201 outcome equal to the receipt |
| CM-04 | CM-03 | Click **Retry/replay last commit** | As CM-03 | The same receipt, "Replayed outcome …" | `POST` with identical body bytes and key; 201 with the stored body | Unchanged: one ledger row, version 1, one stored outcome |
| CM-05 | CM-04; the author applies SELL 1 A through the API after independent approval | Click **Refresh portfolio** | none beyond WS-02 | Live portfolio version 2, CAD 180.00; the receipt still shows version 1, CAD 80.00, A 1, C 2 | `GET /groups/1/portfolio` 200 | Two ledger rows (the API trade) |
| CM-06 | CM-05 | Sign in as non-author, then outsider and replay; sign out and send same command over HTTP without bearer | Tab outcome clears on identity change; current group Writer can read the saved receipt; outsider sees no receipt; workspace closes on logout | Non-author replay 403, outsider 404; anonymous HTTP 401 | Saved receipt GET grants no command authority; frozen bytes/key reauthorized for every replay | No new trade |
| CM-07 | CM-06 | Send the frozen key with a changed body over real HTTP; choose g1-approver1 and click **Retry/replay** | As CM-04 | The stored receipt again | Direct `POST` 409 `IDEMPOTENCY_KEY_REUSED` (valid `Error`); page replay 201 with the stored body | Unchanged: two ledger rows |
| CM-08 | New tab as g1-approver1, BUY 1 C analyzed; the service executes the commit and its response is dropped (targeted control) | Click **Commit proposal** | **Commit proposal** disabled with "The outcome of the last commit attempt … is unknown"; **Retry/replay** enabled; no automatic retry | "Outcome unknown (no response)", "This is not a confirmed failure", how to replay; details status "no response"; the proposal still shown as DRAFT | One `POST` that reached the service and returned 201 there; no response delivered | Proven before the response is dropped: one ledger row, version 1, cash 9000 cents, proposal COMMITTED, one stored 201 outcome |
| CM-09 | CM-08 | Click **Retry/replay last commit** | As CM-03 afterwards | Unknown notice replaced by the receipt equal to the lost body; COMMITTED | Identical body bytes and key; 201 with the stored body, valid `CommitResult`; `GET` portfolio and proposal 200 | Unchanged from CM-08: still one ledger row |
| CM-10 | New tab as g1-approver1, BUY 1 C analyzed at version 0; the author applies SELL 1 A through the API after independent approval (expected error demo) | Click **Refresh portfolio**, then **Commit proposal** | **Commit proposal** disabled after the refusal (the refused scenario is not offered again); **Retry/replay** enabled | Live version 1 while the commit area still names the reviewed scenario and version 0; "409 STALE_PORTFOLIO: the portfolio changed after this review", naming version 1 and the reviewed values, "Nothing was traded"; the reviewed analysis stays shown with the "Reviewed evidence kept" label (TT-04) | `POST` with `expectedVersion` 0, 409 `STALE_PORTFOLIO` with `currentVersion` 1, valid `Error` | Unchanged balances and ledger; one stored 409 outcome for the key |
| CM-11 | CM-10 | Click **Retry/replay last commit** | As CM-10 | The same 409 explanation | Identical bytes and key; 409 with the identical stored body | Unchanged |
| CM-12 | CM-11; the Analyze POST held, then released | Click **Analyze again**, then **Commit proposal** | While Analyze is in flight both commit controls are disabled; then the commit area switches to the new scenario and version 1; the old attempt stays listed until the new click | Receipt at version 2, CAD 190.00 | `POST` with a new key and `{"scenarioId":<new>,"expectedVersion":1}`; 201 | Two ledger rows; proposal COMMITTED |
| CM-13 | CM-12; BUY 1 B analyzed, its stored history removed with SQL (a real legacy row) | Click **Refresh analyses**, then **Commit proposal** | **Commit proposal** enabled for the legacy READY scenario | Creating the proposal clears the previous receipt; "Historical chart unavailable …"; receipt at version 3, CAD 90.00 | `GET` scenario 200 without `history`; `POST` 201 | Ledger row BUY 1 B at version 3 |
| CM-14 | CM-13; BUY 1 C analyzed; the commit response held | Click **Commit proposal**; choose Group 2; release; choose Group 1; click **Retry/replay** | In Group 2 **Retry/replay** disabled ("No commit attempted in Group 2 from this tab."), no attempt listed | Nothing from the late 201 in Group 2; back in Group 1 the frozen attempt is listed and a fresh GET restores the receipt; replay returns the same body | Late 201 delivered and ignored; receipt GET; replay 201 with the same key and stored body | The late commit's ledger row; unchanged by the reads and replay |
| CM-15 | New tab; g1-approver1 authors BUY 3 C, analyzes it and receives independent approval; switch to non-author g1-member | Tab from **Submit review** through **Refresh portfolio snapshot** to **Commit proposal**, press Enter; open **Request and result details**; choose g1-approver1, Tab past **Commit proposal** to **Retry/replay** and press Enter; resize to 390 px | 3 px solid Pine focus outline; Enter activates each control | 403 explanation; details name the `POST`, its body, its `Idempotency-Key`, "Bearer token sent (value hidden)", status 403; then the receipt; at 390 px the controls stack and the attempt and receipt fit with no horizontal scrolling | 403, then the same bytes and key as the author: 201 | The non-author's unbound key executes once as the author: one ledger row BUY 3 C, one stored outcome for that key |

## Workspace at `/`: recovering from a stale approval across tabs

Seed and service as for the CM rows. Two real tabs share the disposable
database but keep their own identity, group, remembered proposals, review and
frozen attempt (each tab has its own `sessionStorage` and page memory). When
the service refuses a commit with 409 `STALE_PORTFOLIO`, the tab keeps the
reviewed scenario on screen with a **Reviewed evidence kept: approval
refused** label naming the attempt's key, the version it sent and the version
the service reported; the selector marks that scenario "approval refused
(stale)" and **Commit proposal** is not offered for it again. Recovery is the
existing **Analyze again**, review, then a separate **Commit proposal** with a
new key; nothing is reanalyzed or committed automatically. A commit response
that arrives after the tab changed its identity, group, proposal or scenario
selection is not shown (no receipt, error, status or details) and its attempt
stays for **Retry/replay**. Rows TT-01 to TT-09 run in order in
`tests/test_browser_stale.py::test_two_tabs_stale_approval_conflict_and_deliberate_recovery`;
TT-10 to TT-12 in `::test_late_responses_and_access_refusals_across_context_changes`,
in a tab whose `AbortController` cannot cancel, holding real responses only.

| ID | Prerequisites | Action | Control states | Visible result | HTTP outcome | Persisted effect |
| --- | --- | --- | --- | --- | --- | --- |
| TT-01 | Tab A as g1-approver1, tab B as g1-approver2, both Group 1 | Tab A: **Create proposal** BUY 1 B, **Analyze proposal**. Tab B: **Create proposal** SELL 1 A, **Analyze proposal**, **Commit proposal** | Tab A's **Commit proposal** enabled for its review; each tab's profile and **Opened in this tab** list hold only its own choices | Tab A: scenario at version 0 named in the commit area. Tab B: receipt CAD 200.00, version 1, no holdings | Tab B `POST …/commit` 201 with `expectedVersion` 0; no commit from tab A | CAD 200.00, no holdings, version 1, one ledger row (SELL 1 A); tab A's proposal DRAFT at draft version 0 |
| TT-02 | TT-01 | Tab A: inspect the freshness line, then click **Refresh portfolio** | Freshness switches to its "differs" style | Before: live version 0 "last loaded"; after: CAD 200.00 version 1, "this analysis describes version 0"; the same saved review; commit area still scenario/version 0 | `GET /groups/1/portfolio` 200 | Read only |
| TT-03 | TT-02 (expected error demo) | Tab A: **Commit proposal** | **Retry/replay** enabled afterwards | "409 STALE_PORTFOLIO: the portfolio changed after this review", saying the reviewed analysis stays shown and labelled; the frozen attempt listed | `POST` with `{"scenarioId":<old>,"expectedVersion":0}` and a fresh key; 409 `STALE_PORTFOLIO`, `currentVersion` 1, valid `Error` | Balances and ledger unchanged; one stored 409 outcome for the key |
| TT-04 | TT-03 | Tab A: open and close **Provenance and method**; resize to 390 px and back | **Commit proposal** disabled with the note naming the refusal and "select Analyze again, review the new scenario, then select Commit proposal: a new attempt with a new key"; **Analyze again** and **Retry/replay** enabled | The old tables and provenance unchanged (equal to the stored JSON) under "Reviewed evidence kept: approval refused (409 STALE_PORTFOLIO)" naming the key, expectedVersion 0 and version 1; the selector entry marked "approval refused (stale)"; at 390 px the label, recovery controls and error fit with no horizontal scrolling | none | none |
| TT-05 | TT-04 | Tab A: **Retry/replay last commit** | As TT-04 | The same 409 explanation and label | Identical body bytes and key; 409 with the identical stored body | Unchanged |
| TT-06 | TT-05 | Tab A: focus **Analyze again** and press Enter; then **Retry/replay last commit** | 3 px focus outline; label hidden for the new scenario; **Commit proposal** enabled for it; the old attempt still listed | The new scenario (its own 202 `Location`) at version 1; proposal terms BUY 1 B and draft version 0 unchanged; after the replay the same 409 while the new review and target stay | `POST …/scenarios` 202 and `GET` of its `Location` 200; no commit sent by analyzing; replay sends the old bytes and key, 409 stored body | A new READY scenario at version 1; proposal row unchanged; no ledger change |
| TT-07 | TT-06 | Tab A: **Commit proposal** | As CM-03 | Receipt CAD 100.00, version 2, B 1; proposal COMMITTED | `POST` with a new key and `{"scenarioId":<new>,"expectedVersion":1}`; 201, valid `CommitResult` | CAD 100.00, B 1, version 2; two ledger rows, one per proposal; stored outcomes 201 (tab B), 409 (old key), 201 (new key) |
| TT-08 | TT-07 | Resend the old stale request with its key over real HTTP | none | none | 409 with the identical stored body | Unchanged |
| TT-09 | TT-08 | Tab A: choose the old scenario in the selector; tab B: **Refresh portfolio** | Tab A's **Commit proposal** disabled (COMMITTED) | Tab A: the old review equal to its unchanged stored JSON, still labelled, "stays readable as history". Tab B: its own profile and receipt kept; CAD 100.00, version 2, B 1 | `GET` scenario 200; `GET` portfolio 200 | Scenario rows unchanged |
| TT-10 | Guarded tab as g1-approver1; proposal 1 BUY 1 C analyzed, proposal 2 BUY 2 C analyzed twice; the commit response held | Choose proposal 1, **Commit proposal**; choose proposal 2; release; **Retry/replay last commit** | "Committing…" while held | Nothing from the late 201 (no receipt, error, status; details name proposal 2's scenario read); proposal 2's review and target stay; the replay shows the stored receipt while proposal 2 stays shown | Late 201 delivered and ignored; replay with identical bytes and key 201 with the stored body | One ledger row for proposal 1 (version 1); unchanged by the replay |
| TT-11 | TT-10; Group 1 portfolio, proposal 2 and scenario reads held | Click **Refresh portfolio**, choose the other scenario, click **Refresh proposal**; choose Group 2 (expected 404), then g2-member; release all three | Loading states superseded | Only Group 2: CAD 100.00, no holdings; no proposal, scenario, error or receipt; details `GET /groups/2/portfolio`; no Group 1 IDs offered | Three late 200s delivered and ignored; `GET /groups/2/portfolio` 404 then 200 | none |
| TT-12 | TT-11 | Non-author attempts Apply; outsider reads/replays; after sign-out send replay over HTTP without bearer | Protected views clear; signed-out workspace closed | 403, 404; anonymous HTTP 401 | Current authorization before replay | No trade |

## Demo launcher: `python3 scripts/demo.py`

A disposable `clearfolio-demo-test-*` project on free ports, removed with its
volume afterwards. The demo image is built from the checkout first with
`--prepare`. Executed in order by
`tests/test_demo_launcher.py::test_launcher_preserves_refreshes_and_resets_only_its_own_project`.
The ordinary project's container ids and start times, database rows and
`.env` bytes are compared before and after.

| ID | Prerequisites | Action | Control states | Visible result | HTTP outcome | Persisted effect |
| --- | --- | --- | --- | --- | --- | --- |
| LA-01 | Images prepared and passcodes configured | Launch disposable demo; sign in | Announced loopback origin; sign-in required | g1-member Group 1 CAD 100.00, A 1, version 0; API trade then CAD 200.00 | Info 200; each account explicitly credential-checked for API tokens | Own demo volume only |
| LA-02 | LA-01 | Relaunch; refresh; sign in again | Old bearer refused; sign-in shown | CAD 200.00, version 1 after login | Old bearer 401; new session 204, bootstrap and portfolio 200 | Data unchanged; both signing secrets rotated |
| LA-03 | LA-02 | Launch with --fresh; sign in again | Fresh start reported | CAD 100.00, A 1, version 0 | Credential check and portfolio 200 | Only disposable demo project reset |
| LA-04 | LA-03, another program listening on the chosen API port (expected error demo) | Run with that `--api-port` | Exit 1 | "Port conflict: …" on stderr; no "ready at" line | none | none |

### Offline rehearsal of the packaged demo

Executed in order by
`tests/test_demo_launcher.py::test_offline_rehearsal_runs_the_whole_workflow_on_prepared_images`
in its own disposable project. Images are prepared online first with
`--prepare`; from then on the launch and the browser need no external network.
Chromium runs with no external name resolution (every host name fails to
resolve), and every request to another origin is aborted and recorded.

| ID | Prerequisites | Action | Control states | Visible result | HTTP outcome | Persisted effect |
| --- | --- | --- | --- | --- | --- | --- |
| LA-05 | Prepared images | Launch without network | Loopback-only ports; no image pull/build/tag | Image files match checkout | Info 200 no-store; unauthenticated bootstrap 401; foreign Host 404 | Demo seeded |
| LA-06 | LA-05; Chromium with no external name resolution (proved: `https://example.com/` fails `ERR_NAME_NOT_RESOLVED`) | Tab A as g1-member: **Create proposal** BUY 1 B, **Analyze proposal**, receive independent approval, switch to g1-approver1 and **Commit proposal** (expected error demo); tab B as g1-approver2: create, analyze, receive independent approval and Apply SELL 1 A; tab A as author g1-member: **Commit proposal** (expected error demo), **Analyze again**, **Commit proposal**; open `/docs` | Empty state first (no proposal, **Commit proposal** disabled, "No commit attempted in Group 1 from this tab."); every view fits 390 px with no horizontal scrolling | Charts, table and readout equal the saved JSON and the independent literals; "403 FORBIDDEN: author required"; tab B's receipt CAD 200.00 version 1; tab A's stale label, then its receipt CAD 100.00 version 2, B 1; Swagger UI's portfolio operation | 201, 202, 200, 403, 201, 409 `STALE_PORTFOLIO`, 202, 201; no request leaves the origin, none fails, and the only console errors are the two signed-out bootstrap 401s, the planned 403 and 409 | Two ledger rows (SELL 1 A, BUY 1 B); CAD 100.00, B 1, version 2; no token in the DOM or browser storage |
| LA-07 | LA-06 | Relaunch, explicitly sign in for scenario read | Same origin | Saved scenario unchanged | Single-account credential flow obtains new bearer; scenario GET 200 | Data retained; ordinary project untouched |

## Extending the inventory

### Revision workspace (#50)

All workspace commands now send the explicitly viewed `expectedRevision`, including
revision 1 in the earlier CM/TT examples. Fresh **Commit proposal** actions require
confirmation of the displayed terms, revision, scenario and Portfolio version;
cancel sends nothing. Retry/replay retains its original exact body and key.

| Row | Setup | Action | Control state | Visible result | HTTP evidence | Database evidence |
| --- | --- | --- | --- | --- | --- | --- |
| RX-01 | Author DRAFT revision 1 with READY and independent approval | Edit side, security, quantity; **Save revision**; reload same URL; keyboard Tab across edit fields at 390 px | Author editor shown; reviewer/applied editor hidden; old result cannot enable Apply | Revision 2 SELL 1 A; Analysis required; no overflow | POST revisions includes viewed revision 1; GET revisions shows current 2 | Immutable rows BUY 1 B and SELL 1 A; no draft ledger effect |
| RX-02 | RX-01 | Open **Revision history** and **View scenario** for revision 1 | Historical result selectable; Apply disabled | Earlier terms, reviewer verdict and saved READY labelled Historical revision 1 | GET saved scenario, not a new admission | Old scenario/results and review retained |
| RX-03 | Real provider, worker manually stepped | Analyze, edit before worker result; inspect old READY; fail new attempt; edit again and inspect older legacy FAILED | QUEUED visible; historical READY cannot enable Apply; older FAILED cannot hide fresh Analyze | Current versus historical revision labels; Analysis required | 202 with expectedRevision; real worker produces READY/FAILED; optional failure absent in legacy fixture | Immutable old worker result remains associated with old revision |
| RX-04 | Revision 2 READY; two signed-in Writers | Awaiting my review; Request changes with empty then supplied reason; Approve same revision | Reason required; request stays queued until same reviewer approves | Missing approval, outstanding request, then approved state | Review includes viewed revision 2; queue refreshed from service | Verdict history retained; current latest verdict governs |
| RX-05 | Review and Apply pages still show revision 1; another tab edits | Submit old review; confirm old Apply | Conflict refreshes current terms; no automatic resend | Current revision 2, Analysis required and not-resent notice | One 409 STALE_REVISION per old intent, followed by reads | No ledger effect or extra review; stale edit/analysis companion test also proves no extra revision/scenario |
| RX-06 | Revision 2 approved; Portfolio version advances | Refresh snapshot; Analyze again; cancel then confirm Apply; reload as author and reviewer; return to Portfolio | Approval retained; stale Portfolio then Ready to Apply; cancel sends nothing | Saved receipt restored for both Writers, scenario provenance; updated cash and version | One new keyed commit with viewed revision 2 and analyzed version 1, 201; GET receipt validates and matches saved response and scenario | Exactly the accepted trade; new Portfolio version 2 |
| RX-07 | Author edit response held after real write, then delivered or dropped | Save; attempt second click; release/drop response; explicitly refresh after unknown outcome | Save, Analyze and review locked in flight; no automatic retry | Saved revision, or outcome-unknown notice then current revision after refresh | Exactly one POST revisions; reads recover actual saved state | Exactly two revision rows and zero ledger rows |
| RX-08 | Applied proposal with saved outcome | Drop receipt read, refresh to recover; delay next read across sign-in as outsider | Read failure keeps terms and evidence; obsolete success cannot restore protected content | Unavailable message, restored receipt, then group-scoped 404 with no receipt/history | Recovered GET receipt validates; delayed real 200 is ignored after access changes | One ledger trade after all reads |

Executed by `tests/test_browser_workspace_revisions.py`; stale edit and analysis
recovery also run in its companion test. Each row is registered in the inventory
check. Browser helpers accept confirmation deliberately and wait for rendered
receipt state before returning.

### Portfolio historical analysis (#51)

The workspace now reads `/groups/{g}/portfolio/history` for its Portfolio sheet;
the earlier WS/CM/TT/LA rows' portfolio fetches and fault controls use this read.
Its `snapshot` has the existing Portfolio shape. The standalone Portfolio API
and Swagger operation retain their original representation.

| Row | Setup | Action | Control state | Visible result | HTTP evidence | Database evidence |
| --- | --- | --- | --- | --- | --- | --- |
| PH-01 | Seeded current Portfolio | Sign in on Portfolio | One Portfolio series between summary and Holdings | Version 0, configured synthetic fixture, cash-inclusive oracle growth | Authenticated history 200 validates; all displayed values from its snapshot/history | No scenarios, outbox, outcomes or ledger writes |
| PH-02 | PH-01 | Focus date inspector; Home, arrows across dates 19/20, End | Keyboard focus; early rolling unavailable | Index 100 initially; null before 20 returns, then daily-decimal volatility | Same validated history points | No writes |
| PH-03 | PH-01 | Click chart midpoint; open data table; resize to 390 px | Pointer and disclosure operable | Correct date; 61 rows; warm-up gaps; controls fit without page overflow | Same validated history points | No writes |
| PH-04 | Version 0; author and independent reviewer | Analyze SELL 1 A, approve, confirm Apply; return to Portfolio and detail | Apply refreshes sheet and one-series charts together | CAD 200, no shares, version 1; flat growth 100 and later zero risk; paired detail remains saved | Provider-backed READY, validated commit 201 and history 200 | One SELL ledger row and matching cash/holdings/version |
| PH-05 | Abort disabled; real old history response held | Change snapshot, sign out/in to new context; deliver old read | Busy, refresh disabled and plots cleared while loading | Only new version and its chart survive late delivery | Both real history responses validate; old 200 ignored | Updated snapshot; no read-created jobs or ledger |
| PH-06 | PH-05 | Abort history (expected error demo), then Refresh; malformed warm-up and recovery | Error clears sheet/plots; explicit refresh enabled | No response/Invalid response, then matching snapshot and chart | Recovered history 200 validates; targeted malformed control | No writes |
| PH-07 | Zero cash and no holdings | Sign in; then update snapshot to positive cash and Refresh | Snapshot remains visible; undefined-weight chart unavailable; refresh recovers | CAD 0, version 1 and explicit unavailable reason, then cash-only chart at version 2 | Both history reads are valid 200 responses | No scenario, outbox, ledger or outcome write |

Executed by `tests/test_browser_portfolio_history.py`, registered in the
inventory check. Existing paired history tests continue to cover unavailable
legacy history without substituting live Portfolio data.

### Inventory maintenance rules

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

Author Apply gates are additionally exercised by tests/test_browser_commit.py::test_author_sees_blocked_apply_and_receipt_after_independent_review: the browser disables Apply and names missing approval or an outstanding request; direct HTTP additionally proves 409 APPROVAL_REQUIRED and 409 CHANGES_REQUESTED. Independent approval then enables author Apply and receipt. CM receipt and TT stale cases arrange independent approval before author Apply.


### Credential-checked session evidence (#46)

Identity changes in these workflow rows now use **Sign out**, then **Sign in**
with the configured username/passcode. There is no account-token picker.
Actors described as separate tabs use independent Chromium browser contexts
(profiles). An anonymous domain request is sent directly over HTTP because
sign-out closes the workspace. Protected HTTP operations still return 401 when a bearer is absent or invalid.

`tests/test_browser_sign_in.py` proves recoverable bad credentials, two
independent profiles, identity/group display, seeded Portfolio, logout that
leaves the reviewer signed in, reload, real session expiry and fresh sign-in.
`tests/test_demo_session.py` covers ordinary mode, loopback/Origin guards,
tampered cookies, no cookie authorization of domain routes and configuration
failure. Live conformance covers every new operation/status pair; the offline
launcher rehearsal explicitly authenticates every account it needs. Passcodes
are generated in test configuration and never recorded in evidence.

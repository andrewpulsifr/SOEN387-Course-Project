## Problem Statement

ClearFolio's Shared Paper Portfolio service implements safe collaborative paper trading, but its Swagger testing interface makes the presenter manually carry tokens, proposal IDs, scenario IDs, reviewed versions and retry keys between requests. That obscures the product workflow and makes it hard to demonstrate how a proposed trade changes the portfolio.

The existing arithmetic fixture intentionally repeats prices. A raw daily-return plot repeats the same pattern, and rolling volatility is constant, so changing the chart style does not produce a meaningful comparison over time. A useful demo needs a reproducible nonrepeating synthetic history, a clear current-versus-proposed comparison and explicit separation between historical analysis and actual trade execution.

The frontend must also be verifiable by its implementer. Backend tests, screenshots of a static study or buttons that merely look clickable cannot establish that the demo works.

## Solution

Extend the milestone service in #1 with a small, branded, same-origin Flask workspace using plain HTML, CSS and JavaScript. Its central flow is **create/open a proposal → inspect saved terms → analyze → review → commit → verify the receipt**. Keep the six existing domain operation URLs and their authorization, error, concurrency and idempotency semantics.

The review contains current/proposed summary tables and two aligned historical views: hypothetical growth from index 100 and rolling 20-observation daily volatility. The server computes and persists this history with the scenario and exposes it through the existing scenario read operation. An explicit local demo launcher selects the reviewed richer fixture and prepares seeded identities in a dedicated persistent Compose project. The normal fixture and its independent oracle remain intact.

Acceptance requires the implementer to drive the actual frontend in Chromium against real HTTP routes and disposable PostgreSQL, verify every control and inspect its visible and persisted effects.

## User Stories

### Launch and identities

1. As a presenter, I want one documented Python launch command so I can start the demo without manually preparing tokens.
2. As a presenter, I want a nonopening launch option so the same setup works in a headless verification process.
3. As the owner, I want a dedicated demo Compose project and database volume so rehearsals cannot reset my ordinary project.
4. As a presenter, I want normal launches to preserve demo state and an explicit fresh option to reset only the demo project so rehearsal is both durable and repeatable.
5. As a presenter, I want the launcher to discover its actual API origin and detect port conflicts so it cannot open an unrelated healthy service.
6. As a presenter, I want online preparation separated from offline launch so the classroom demo needs no external assets or network access.
7. As the owner, I want credential-bearing demo mode disabled by default and published only on host loopback so ordinary startup does not expose demo identities.
8. As a presenter, I want the eight seeded identities and an Unauthenticated option available so I can demonstrate membership, approver permissions and rejection paths.
9. As a presenter, I want group and identity choices independent so I can make a real cross-group access attempt.
10. As a presenter, I want clear token-expiry recovery through rerunning the launcher and reloading so an expired rehearsal session is recoverable.
11. As the owner, I want signing authority kept server-side and tokens excluded from persistent browser storage, source, logs and reports so preparation does not expose credentials.

### Portfolio and proposals

12. As a member, I want cash in CAD, holdings and the live portfolio version visible so I know the starting state.
13. As a member, I want an explicit no-holdings state and a working portfolio refresh so empty and changed portfolios are understandable.
14. As a presenter, I want a fresh demo to open as the Group 1 member with BUY 1 B prefilled so the documented example is quick to start.
15. As a member, I want editable BUY/SELL, A/B/C and positive whole-share quantity inputs so I can review different trades.
16. As a member, I want invalid input explained without silent coercion so I can correct the form.
17. As a member, I want Create proposal to open the server's saved proposal so the displayed trade is the persisted one.
18. As a member, I want drafting to leave balances and version unchanged so considering a trade does not execute or reserve it.
19. As a member, I want to open a proposal by ID so another tab or approver can review it without a new listing endpoint.
20. As a member, I want a group-scoped Opened in this tab selector so I can revisit known proposals without pretending it lists every server proposal.
21. As a member, I want refreshed immutable terms, original draft version and DRAFT/COMMITTED state so I can identify the saved decision.

### Scenarios and historical review

22. As a member, I want Analyze proposal to follow the returned 202 status URL so I see the scenario I actually requested.
23. As a presenter, I want the real READY result shown without staged delays so the demo reflects the synchronous milestone implementation.
24. As a member, I want real insufficient-cash/share conflicts explained so an infeasible draft is not shown as analyzable.
25. As a member, I want historical scenario selection and refresh so previous analyses remain accessible.
26. As a reviewer, I want current/proposed cash, value, holdings, weights, mean and full-window sample volatility together so I can compare the effect of the trade.
27. As a reviewer, I want the live portfolio version distinguished from the analyzed version so a historical Current view cannot be mistaken for live state.
28. As a reviewer, I want valuation date, date range, observation count and fixture/calculation versions visible in details so the result is reproducible.
29. As a reviewer, I want both allocations plotted over identical historical dates and prices so the comparison changes allocations rather than datasets.
30. As a reviewer, I want growth normalized to 100 so cumulative behavior, declines and recovery can be compared on a common basis.
31. As a reviewer, I want the fixed-weight, daily-rebalanced, fractional and no-cost assumptions stated so the analytical curves are not mistaken for whole-share ledger performance.
32. As a reviewer, I want rolling 20-observation daily volatility so I can see when variability changes.
33. As a reviewer, I want unavailable warm-up values shown as gaps so missing estimates cannot be mistaken for zero risk.
34. As a reviewer, I want rolling volatility distinguished from full-window volatility so different measures are not relabelled as the same result.
35. As a reviewer, I want favorable, increased-risk and all-cash comparisons displayed faithfully so the UI does not promise that every proposal improves returns or risk.
36. As a reviewer, I want stable axes, direct labels and keyboard-readable values so I can compare both series without relying on color or hovering.
37. As a reviewer, I want older READY scenarios without history to retain their tables and show Historical chart unavailable so an optional addition does not invalidate existing work.
38. As a reviewer, I want scenario history returned unchanged after portfolio updates and restarts so the evidence I reviewed stays truthful.
39. As a reviewer, I want stale plots cleared during selection, access failure or invalid responses so another scenario's data cannot appear to be the selected result.

### Approval and recovery

40. As an approver, I want the commit area to identify the proposal, selected scenario and reviewed version so I know exactly what will be submitted.
41. As a presenter, I want a member to be able to attempt Commit and receive the real 403 so authorization is demonstrated through an ordinary control.
42. As an approver, I want a successful commit receipt followed by refreshed portfolio/proposal state so I can see the actual transaction and durable change.
43. As an approver, I want the receipt distinguished from later live state so another trade cannot silently rewrite my recorded outcome.
44. As a member, I want committed proposals to preserve historical analysis while preventing fresh analysis/commit actions so resolved work stays readable.
45. As an approver, I want duplicate submission disabled while a mutation is in flight so a double click cannot create redundant requests.
46. As an approver, I want a lost commit response labelled Outcome unknown so uncertainty is not presented as a confirmed failure.
47. As an approver, I want Retry/replay last commit to preserve the exact method, group, path, serialized body and key so the retry resolves the original attempt without another trade.
48. As an approver, I want stored business failures replayed unchanged and key reuse with a different request rejected so retry semantics remain consistent.
49. As a stale approver, I want the real version conflict displayed with the old comparison preserved and labelled so I understand why approval failed.
50. As a stale approver, I want Analyze again followed by another deliberate commit with a fresh key so new analysis never becomes automatic approval.
51. As an approver, I want portfolio refresh to leave my reviewed expected version unchanged so an old approval cannot silently become a new one.
52. As a member, I want uncertainty after draft/scenario creation explained without blind automatic POST retries so an interrupted request does not invisibly create duplicates.

### Browser context and presentation

53. As a reviewer, I want identities and selections independent between tabs so another tab cannot alter my reviewed context.
54. As a member, I want protected data cleared and re-fetched after changing identity/group so cached details cannot substitute for current authorization.
55. As a reviewer, I want late responses from obsolete contexts ignored so they cannot replace the selected proposal, charts, receipt or errors.
56. As a presenter, I want real 401, 403 and 404 outcomes visible and explained so the demo shows service boundaries without revealing old protected views.
57. As a presenter, I want ClearFolio branding, aligned figures and a readable working sheet so the product is understandable without dashboard clutter.
58. As a keyboard user, I want labelled fields, visible focus, working disclosures and a narrow stacked layout so every essential action and value is accessible.
59. As a presenter, I want request/result details without bearer tokens and a working API-docs link so I can explain the contract safely.

### Verification

60. As the owner, I want a complete control inventory with meaningful expected outcomes so every button, form, selector, link, disclosure and chart interaction is exercised.
61. As the implementer, I want repeatable Chromium setup and a proven browser-control command so verification can run in the actual headless ticket environment.
62. As the owner, I want browser actions to use real HTTP routes and disposable PostgreSQL so page-load checks or fake APIs cannot substitute for functionality.
63. As the owner, I want mutation, rejection and replay tests to verify persisted balances, versions and ledger counts so visible success cannot hide duplicate execution.
64. As the owner, I want an actual server-committed request with its response lost before the browser confirms it so uncertain-result retry is tested end to end.
65. As the owner, I want independent numerical expectations for the original and richer fixtures so production calculations cannot generate their own expected answers.
66. As the owner, I want inspected screenshots and console/network evidence so rendering, accessibility, offline assets and recovery states are verified.
67. As the owner, I want missing browser access or dependencies to fail explicitly so required checks cannot silently skip.
68. As the owner, I want the full current pytest suite, existing DoD checks and required review/class-alignment process preserved so the frontend does not weaken the service.

## Implementation Decisions

### Scope and architecture

The owner confirmed this scope and the testing seams before synthesis. Extend #1's service and supersede its custom-client deferral; do not reopen its locking, authorization or durable-idempotency decisions. Routes remain HTTP-only, services orchestrate authorization/snapshots, pure risk functions calculate financial values, and the data layer persists results. No route imports the database layer.

Use plain same-origin HTML/CSS/JavaScript, no separate client service or required frontend build process. Bundle runtime assets locally, including any chart dependencies. Retain Swagger UI, health endpoints, request IDs, the JSON error catalog, curl fallback and terminal race/unsafe-control evidence. Default production-style startup remains debug-off.

The six operations remain draft proposal, read portfolio, read proposal, request scenario, read scenario and commit proposal. Page/asset routes support the workspace; no login, role lookup, listing, edit, delete, reject or cancel operation is introduced. The only new domain response capability is optional persisted history on the scenario read.

### Local demo launch and credentials

Provide one documented Python launcher with nonopening mode, explicit fresh reset and documented API/database port overrides. Use a dedicated stable Compose project and volume; normal runs preserve it, fresh resets only it, and neither run resets the ordinary project or rewrites its environment file. Discover this project's published API binding and wait for readiness; never select another listener merely because it returns healthy. Keep fixture choice stable in the persistent demo project.

Document online image/browser preparation separately from offline launch. The normal offline run uses prepared images and bundled assets rather than rebuilding/downloading. The packaged submission includes all runtime UI/demo assets; supporting research stays outside the submission, and submitted docs do not link to excluded material.

Explicit demo mode defaults off and publishes its credential-bearing page on host loopback only. Prepare one-hour signed tokens at launch/startup for exactly the eight existing seeded subjects, hold them in API startup memory and supply them only in the enabled no-store demo page. No HTTP request can mint an arbitrary subject. The browser never receives the signing secret. The fixed profile selector grants its local visitor those demo identities, while every domain request still uses real bearer verification and current database authorization.

Rerunning the launcher recreates only the dedicated demo API and refreshes its prepared credentials, preserving database state; reload obtains them. Explain this recovery after expiry. Tokens never enter persistent browser storage, source control, logs, disclosures, screenshots or verification reports. The subjects are `g1-member`, `g1-approver1`, `g1-approver2`, `g1-outsider` and the corresponding `g2-*` subjects, plus an Unauthenticated option with no token. Group/profile choices remain independent. Role labels explain the seeded personas; they are not authorization checks.

### Proposal-centered state and controls

Use one working sheet with saved trade terms, scenario comparison, advisory next step, explicit commit area and receipt. DRAFT remains unresolved even with READY analysis; do not add Mark ready, APPROVED, REVIEWED or a separate approval. A freshness indicator only compares the last-loaded state, never guarantees that the server has not changed.

Required controls: group selector; profile selector; portfolio refresh; BUY/SELL, A/B/C and whole-share quantity inputs; Create proposal; proposal-ID Open; group-scoped Opened in this tab selector; proposal refresh; Analyze proposal/Analyze again; historical scenario selector; scenario refresh; Commit proposal; Retry/replay last commit; request/result/audit disclosures; API-docs link; and the actual chart date/value interactions chosen for the implementation. Every introduced control belongs to the browser inventory.

A fresh demo starts as the Group 1 member with BUY 1 B prefilled. Drafting opens the saved response and reserves nothing. Opening or selecting a proposal re-fetches its persisted terms/state. Scenario creation selects the ID actually returned and follows its status URL; it must not substitute a concurrently created latest scenario. The real milestone computes synchronously and returns READY on first poll; do not stage a queue or delay.

Keep active context and remembered IDs per tab, IDs scoped by group. A remembered ID is only a lookup candidate, not cached authorization or an assertion that all proposals are listed. On identity/group change, clear protected views and re-fetch before displaying details. Cancel obsolete requests where possible and also reject late responses by context generation/identity before rendering tables, histories, errors or receipts.

Permit a member's Commit attempt with Approver required guidance so the actual 403 can be demonstrated. Missing/invalid credentials and hidden/cross-group resources produce the existing real 401/404; clear previous protected data. Opening a different scenario clears obsolete plots until the new result is validated. Contract-valid non-READY UI handling may use focused response control; adding asynchronous backend lifecycle behavior is out of scope.

### Historical model and minimum response interface

For each security/date, use the observed simple return. Apply the scenario's fixed final valuation-date weights to that same dated return sequence; cash contributes zero. Reuse one pure server sequence for existing summary metrics and history. Mean still divides by 60 and full-window sample variance by 59. Release the input snapshot before calculation as today.

Growth begins at 100 on the first price date and geometrically chains the fixed-weight daily returns. This implies hypothetical daily rebalancing, fractional analytical positions and no costs. It is not a literal whole-share ledger replay, static-share buy-and-hold analysis or forecast. Do not promise improvement or require a proposed winner at each date.

Rolling daily volatility is the sample standard deviation of exactly 20 trailing returns, denominator 19. Its final value is not the full-window volatility. There are 61 growth positions and 60 return observations: the initial position and first 19 return positions have unavailable rolling values, followed by 41 defined values. Preserve genuine zero risk for all-cash portfolios.

Update OpenAPI before implementation and extend its strict schemas deliberately. The optional `history` object has an explicit method version defining the fixed-weight, daily-rebalanced, cost-free model, growth base 100, growth-index units, daily-decimal volatility units, rolling window 20 and sample degrees-of-freedom adjustment 1. Its ordered points contain one ISO date and paired Current/Proposed growth indices and nullable rolling volatilities. Growth indices are finite positive numbers; defined volatilities are finite nonnegative numbers. Both allocations share the sequence. Formalize these semantics in JSON Schema, retaining the existing closed-object validation style and parent proposal/version/fixture/calculation metadata.

New READY scenarios under either supported fixture include complete server-calculated history, persisted atomically with the result. Existing scenario JSONB can hold it without inherently requiring a SQL migration. GET returns the saved data and never recalculates, enriches or backfills a snapshot. Older READY results may legitimately omit history: show Historical chart unavailable, retain their original tables/provenance and preserve existing commit eligibility. Optional absence is not a new approval blocker. Present-but-malformed history is an invalid response, distinct from legitimate omission; never silently use another fixture, scenario or live weights.

### Reviewed demo fixture and numerical expectations

Keep the original arithmetic fixture, normal default and independent oracle regressions unchanged. Explicit demo configuration selects `prices-demo-v2`, an immutable synthetic fixture with 61 aligned positive cent-exact prices. Its final A100/B100/C10 prices preserve the existing trade costs and seed holdings valuation while risk figures appropriately differ from the original oracle.

The complete reviewed price table is included below, so this issue does not depend on unpublished local artifacts. Use the same fixed data for every proposal and both allocations. Do not regenerate it at startup or select a new path to make a proposal win. Current is A50%/cash50%; BUY 1 B is A50%/B50%; BUY 1 A is A100%; SELL 1 A is cash100%, each with final valuation-date total CAD200.

| Allocation | Final index | Mean daily return | Full-window daily volatility | Last-20 daily volatility |
| --- | ---: | ---: | ---: | ---: |
| Current | 102.03675505890406504774 | 0.00038639951380095093820748 | 0.010113493402141265753738 | 0.0071130860785114424615924 |
| BUY 1 B | 104.12526543335814410642 | 0.00070111497467357772764389 | 0.0074432226491648297692489 | 0.0054607465988065103163374 |
| BUY 1 A | 103.48752975266480389113 | 0.00077279902760190187641496 | 0.020226986804282531507476 | 0.014226172157022884923185 |
| SELL 1 A | 100 exactly | 0 exactly | 0 exactly | 0 exactly |

These expectations were independently derived from cent-exact prices using rational arithmetic for returns/index/variance and high-precision square roots, without calling production risk functions. Absolute error tolerance is 1e-12 for unrounded calculations; check display rounding separately. BUY 1 A doubles Current's mean and both volatilities, not its compounded index. Current beats BUY 1 B on 25 individual return dates. Preserve these trade-offs.

Prices/index run September 1–October 31, 2026. Returns run September 2–October 31. Rolling values are null through September 20, first defined September 21 using September 2–21 returns. The last rolling window uses October 12–31 returns and therefore the October 11 price as its starting observation. These synthetic dates include weekends: label the window 20 observations, not actual trading sessions.

### Branding and chart presentation

Use a paper-and-ink working sheet: Paper `#F4F0E6`, Surface `#FFFDFA`, Ink `#24271F`, Muted `#62665B`, Pine `#304B3C`, Copper `#A74B30`, decorative Rule `#C9C9B9`. ClearFolio is the wordmark; Shared Paper Portfolio is the descriptor. Use Georgia/serif wordmark and main headings, system sans-serif controls/body and tabular numeric figures. Keep surfaces flat, corners modest and sections ruled; avoid decorative gradients, floating-stat-card clutter and ornamental animation.

Pine primary actions use Surface text; secondary actions use Ink text with a visible Muted boundary. Keep a visible focus indicator. Rule is decorative only. Principal text/button contrast pairs exceed 4.5:1; this does not replace a rendered accessibility check.

Show the two historical views aligned by date, Current as solid Pine and Proposed as dashed Copper, with labels and accessible numeric values independent of color/hover. Use straight segments between observed points. Growth has a readable index domain containing both series; volatility starts at zero. Keep domains stable during inspection. Do not smooth unsupported extrema or combine their units on dual axes. The interface labels a synthetic hypothetical comparison and can show either higher or lower proposed risk/return.

CAD strings retain two places; risk statistics remain historical daily decimals, not percentages or annualized figures; growth is an index. Display rounding changes labels only, not geometry/calculation values. Provide method/audit details and keyboard-readable date/value access with an accessible HTML equivalent. Historical selection updates both plots and tables together. A new invalid/non-READY selection cannot inherit the previous plot.

Use labelled native controls, visible loading/disabled/error feedback and a stacked narrow-window layout. Essential actions/values must work without hover. Prototype library controls are not automatically required; every actual control is tested. The preview used a remote chart runtime; the application must bundle its real runtime assets locally.

### Commit, replay and stale recovery

Keep the approved backend protocol: authorization from current database membership/role, portfolio row lock, expected-version check, linked READY scenario and feasibility checks, one atomic ledger/balance/proposal/version/idempotency outcome. Do not add history availability to server commit eligibility.

Commit sends the selected scenario and version actually reviewed. A portfolio refresh must never silently rewrite them. After success show the saved transaction/proposal/resulting version/cash/holdings, then refresh portfolio/proposal; the receipt remains distinct from later live state. Committed proposals keep historical scenarios readable but have no fresh analysis/commit action; exact replay remains available.

Disable mutation submission in flight. Only commit is idempotency-protected. Freeze its group, method, path, serialized body bytes and key. A lost response means Outcome unknown, not failure, and exposes the exact retry. Business failures remain bound to their original keys; same key/different request stays rejected. Draft/scenario uncertainty is explained without blind automatic POST retries.

After a real stale conflict, preserve and label the old comparison, request a fresh scenario, review it and require a separate deliberate commit with a new key. Do not auto-refresh/reanalyze-and-commit, introduce an approval queue or hide the backend conflict by substituting a new version just before submission.

### Course implementation references and adaptations

Every implementation ticket must carry the relevant chapter/concept, locator, taught pattern and deliberate adaptation, and follow the repository's class-alignment procedure.

| Area | Course source / reusable example | Application and adaptation |
| --- | --- | --- |
| Contract and conformance | Ch. 2 §§2.6–2.8; chapter-2 OpenAPI and live `schema_for` conformance example | Extend strict scenario schemas first; preserve six operations; add actual browser behavior to HTTP conformance. |
| Evolution and errors | Ch. 3 §§3.6–3.7; versioned reference contract | Optional history supports old persisted results; malformed and absent history have distinct meanings; retain existing errors. |
| Idempotency | Ch. 3 §§3.2–3.4; chapter-3 raw-byte request identity; Assignment 2 atomic PostgreSQL idempotency | Preserve method/path/raw-body/group identity, stored successes/failures and current authorization before replay; UI separates exact retry from new approval. |
| Layers and pure tests | Ch. 5 §§5.3, 5.4.3–5.4.5, 5.5; reference app/service/domain and divergence listing | Reuse pure fixed-weight return construction for summaries/history, independently verify calculations and keep financial rules out of JavaScript. |
| Persistence | Ch. 6 §§6.1, 6.8–6.9; repository seam, ordered migrations and Assignment 2 restart harness | Preserve migrations and immutable scenario results; JSONB history does not inherently require a new migration; isolate demo/test databases. |
| Concurrency and freshness | Ch. 7 §§7.1.3–7.1.4; row-lock/version examples; ADR-0003/0006 | Preserve the portfolio commit protocol and explicit renewed approval across think time; historical plots use the reviewed snapshot. |
| Authentication | Ch. 8 §§8.2–8.5; signing/verification/scope reference; ADR-0004 | Local seeded profiles simplify rehearsal without weakening real token verification or database authorization. |
| 202 status resource | Proposal p3 §6 and ADR-0002 | Preserve 202/status URL with READY on first poll; do not add the deferred worker. |

## Testing Decisions

### Confirmed seams and proof standard

The owner confirmed **actual Chromium controls → real HTTP routes → disposable PostgreSQL** as the primary application boundary, supplemented by independent pure numerical input/output checks. Reuse the existing disposable-database and live-server foundations. Test public behavior and persisted invariants, not private helper names, SQL text or mock-call order.

Provision Python Playwright and Chromium with repeatable documented setup and prove that the actual headless implementation environment can launch and drive the app. Do not assume that browser tools available in another interactive session are available to a ticket process. Missing dependencies/browser access must fail explicitly rather than skip. No additional skill package is a substitute for an actual working runtime.

Online test preparation uses the project's Python dependency setup, then `python3 -m pip install pytest-playwright` and `python3 -m playwright install chromium`; record/pin the tested dependency versions in the project test setup. Register a strict `browser` pytest marker and provide `python3 -m pytest -m browser --browser chromium` as the focused browser loop. The full `python3 -m pytest` run also includes these required cases; do not exclude them by default. The implementer must run the focused command successfully against the real app before claiming browser access is ready.

Maintain a control inventory covering every introduced button, form, selector, link, disclosure and chart interaction. Each entry names prerequisites, action, enabled/disabled/loading/recovery states, expected visible result, HTTP outcome and persisted effect where relevant. Execute every entry. A title/page-load assertion, generated placeholder, commented-out click or screenshot without functional assertions is not proof.

### Required behavior coverage

| Finding IDs | Required acceptance evidence |
| --- | --- |
| F01–F04 | Real saved scenario history supplies both aligned plots/tables; API schema, fixture identity, fixed-weight/growth method, metadata and units agree; no browser financial recomputation or extra domain operation. |
| F05–F08 | Independent four-allocation expectations above, growth recurrence/base point, full-window-versus-rolling distinction, 20 unavailable initial positions, 41 defined estimates, exact window dates and genuine cash zeros. Original fixture oracle passes separately. |
| F09–F10 | Stored histories/provenance survive portfolio changes and restart; GET does not backfill/recompute. Legacy READY without history remains readable/eligible. New/legacy/invalid/missing/non-READY selection transitions clear obsolete plots correctly. |
| F11–F13 | Complete real control inventory; BUY and SELL forms, invalid quantities, draft/open/remembered/refresh behavior, no draft reservation, 202/status URL selection and genuine infeasible-trade errors. |
| F14–F15 | Real unauthenticated 401, member Commit 403 and outsider/cross-group 404; independent tabs; re-fetch after context change; deliberately delayed obsolete responses cannot leak or replace state. |
| F16 | A clicked commit produces one durable ledger row, expected cash/holdings/version and COMMITTED state; receipt and refreshed live state are correct and distinct. |
| F17 | Suppress double submission. Let a request actually commit on the server, then withhold/lose its response before browser confirmation. Outcome unknown followed by exact retry returns the saved result and leaves one trade. Stored business failures replay; changed request/same key rejects. |
| F18 | Two actual tabs share the same disposable DB. One changes the portfolio; the other submits its genuinely reviewed old version, receives the real conflict, reanalyzes/reviews and only then explicitly commits with a fresh key. Portfolio refresh does not rewrite an old approval. |
| F19 | Actual launcher at its discovered origin, automatic profiles, isolated fresh/preserve behavior, credential refresh/reload and unchanged ordinary-project data. |
| F20–F21 | Inspected main-review/chart/receipt/stale/error screenshots, keyboard/narrow-layout/accessibility checks, console/network evidence and offline rehearsal; full current pytest and all existing DoD obligations remain applicable. |

The main flows must not use a fake API. Targeted response/network control is permitted for obsolete-response timing, a genuinely executed commit's lost response, and contract-valid non-READY/malformed frontend states that the current healthy service cannot produce. Such controls do not replace real mutation/readback/ledger assertions.

The existing restart-durability script remains standalone and is not folded into pytest. Existing concurrency and unsafe-control harnesses remain terminal evidence. Keep the full current pytest suite green before any closing implementation commit. Complete the normal class-alignment comment/journal steps and both Standards/Spec review axes; inspect and resolve findings before closing. Review new browser tests for independent behavioral proof as well as implementation correctness.

The original ten completion checks remain required: (1) the three protected commit races, (2) deterministic unsafe oversell reproduction, (3) stored replay and changed-request key rejection, (4) missing/forged/expired/wrong-audience 401 plus member 403 and cross-group 404, (5) live OpenAPI schema conformance, (6) independently derived original-fixture mean/volatility, (7) two ordered migrations and restart durability, (8) debug-off structured JSON errors without stack traces, (9) a failing check for route imports of the database layer, and (10) a clean Compose startup. The new historical and browser evidence adds to these checks.

### Required completion report

Report exact setup/run/test commands, target origin, browser/runtime versions, each inventory row's result, numerical checks, inspected screenshots and relevant console/network outcomes. Redact credentials. Report expected error-demo responses separately from unexpected failures. Every child ticket must include its applicable browser gate; the final integrated acceptance cannot be delegated to later manual checking by the owner.

The visual prototype established rendering and its own legend/keyboard/value interactions only. It embedded precomputed data and used a remote runtime, and retained no machine-readable interaction trace. It did not establish live application behavior, offline operation or all application controls. Do not count it as completion evidence for this feature.

## Out of Scope

- Live market quotes, a new external provider, calibrated financial predictions or promised return improvement.
- Buy-and-hold/share-drift analysis, annualization, transaction costs or a new finance model beyond the existing fixed-weight convention and specified history measures.
- Worker/outbox/asynchronous lifecycle implementation, staged queue animation or the separately deployed mock provider.
- New domain operation URLs, login/role lookup, proposal/ledger/security listing, proposal editing/deletion/rejection/cancellation, review assignments or extra proposal states.
- Automatic approval after reanalysis, approval queues, changing commit precedence, weaker authorization or altered durable-idempotency semantics.
- React/Next.js scaffolding, a separate frontend deployment, externally hosted runtime assets or copying a prototype CDN dependency into the offline application.
- Safari/Firefox/mobile-browser certification; desktop Chromium is required, with a readable narrower stacked layout.
- Counting static previews, HTML inspection, code review alone or silently skipped browser tests as acceptance.

## Further Notes

This spec extends #1 rather than replacing its service guarantees. The owner confirmed the consolidated scope and testing seams before publication. Implementation/ticket decomposition is a later workflow; a published spec is not evidence that the application has been built or accepted.

Research supports geometrically chained [cumulative-return comparisons](https://search.r-project.org/CRAN/refmans/PerformanceAnalytics/html/chart.CumReturns.html), [rolling performance views](https://search.r-project.org/CRAN/refmans/PerformanceAnalytics/html/chart.RollingPerformance.html) and the distinction between [fixed target weights and unrebalanced holdings](https://search.r-project.org/CRAN/refmans/PerformanceAnalytics/html/Return.portfolio.html). The 20-observation window and paired layout are the confirmed product choices. GitHub's proposal/detail/readiness pattern informs the flow without importing its draft/approval states.

### Normative reviewed demo prices

Fixture identity is `prices-demo-v2`, currency CAD. The table is the complete reviewed immutable price content; encode every row for each security as dated two-decimal CAD prices. Preserve the existing fixture's shape/count rules. Formatting of a runtime JSON file may differ, but version, currency, dates and all price strings must match. The retained canonical JSON source has SHA-256 `e8a7f97ef39b71c33e99ce2e2507a89ca3de5afad4563badca0a890880b1eef6`.

The source was one predeclared deterministic synthetic path, not live market data or a path chosen per proposal. It supplies changing conditions while preserving final execution prices. The original arithmetic fixture remains a separate unchanged default/regression source.

| Date | A CAD | B CAD | C CAD |
| --- | ---: | ---: | ---: |
| 2026-09-01 | 96.63 | 96.56 | 10.00 |
| 2026-09-02 | 96.40 | 96.78 | 10.00 |
| 2026-09-03 | 96.94 | 95.66 | 10.00 |
| 2026-09-04 | 97.34 | 96.01 | 10.00 |
| 2026-09-05 | 97.73 | 95.72 | 10.00 |
| 2026-09-06 | 97.74 | 95.55 | 10.00 |
| 2026-09-07 | 97.85 | 96.19 | 10.00 |
| 2026-09-08 | 97.26 | 97.60 | 10.00 |
| 2026-09-09 | 96.89 | 96.67 | 10.00 |
| 2026-09-10 | 97.07 | 96.36 | 10.00 |
| 2026-09-11 | 95.75 | 96.99 | 10.00 |
| 2026-09-12 | 95.31 | 97.25 | 10.00 |
| 2026-09-13 | 92.33 | 98.37 | 10.00 |
| 2026-09-14 | 93.50 | 98.54 | 10.00 |
| 2026-09-15 | 92.92 | 98.68 | 10.00 |
| 2026-09-16 | 93.32 | 98.78 | 10.00 |
| 2026-09-17 | 93.78 | 98.15 | 10.00 |
| 2026-09-18 | 92.67 | 97.46 | 10.00 |
| 2026-09-19 | 88.44 | 98.53 | 10.00 |
| 2026-09-20 | 87.82 | 98.86 | 10.00 |
| 2026-09-21 | 88.73 | 98.52 | 10.00 |
| 2026-09-22 | 93.93 | 97.89 | 10.00 |
| 2026-09-23 | 96.07 | 97.33 | 10.00 |
| 2026-09-24 | 97.79 | 96.81 | 10.00 |
| 2026-09-25 | 92.75 | 99.09 | 10.00 |
| 2026-09-26 | 92.37 | 98.55 | 10.00 |
| 2026-09-27 | 91.51 | 98.91 | 10.00 |
| 2026-09-28 | 88.46 | 100.34 | 10.00 |
| 2026-09-29 | 88.02 | 101.80 | 10.00 |
| 2026-09-30 | 92.74 | 100.25 | 10.00 |
| 2026-10-01 | 91.23 | 101.23 | 10.00 |
| 2026-10-02 | 92.98 | 101.71 | 10.00 |
| 2026-10-03 | 92.00 | 101.91 | 10.00 |
| 2026-10-04 | 87.14 | 104.92 | 10.00 |
| 2026-10-05 | 88.92 | 104.24 | 10.00 |
| 2026-10-06 | 88.29 | 104.20 | 10.00 |
| 2026-10-07 | 89.97 | 104.11 | 10.00 |
| 2026-10-08 | 88.82 | 104.58 | 10.00 |
| 2026-10-09 | 88.70 | 105.40 | 10.00 |
| 2026-10-10 | 90.21 | 103.81 | 10.00 |
| 2026-10-11 | 90.89 | 103.96 | 10.00 |
| 2026-10-12 | 90.70 | 104.02 | 10.00 |
| 2026-10-13 | 89.62 | 104.20 | 10.00 |
| 2026-10-14 | 90.23 | 104.22 | 10.00 |
| 2026-10-15 | 93.96 | 102.35 | 10.00 |
| 2026-10-16 | 93.63 | 103.20 | 10.00 |
| 2026-10-17 | 93.10 | 103.33 | 10.00 |
| 2026-10-18 | 94.48 | 101.31 | 10.00 |
| 2026-10-19 | 96.11 | 101.45 | 10.00 |
| 2026-10-20 | 95.15 | 101.47 | 10.00 |
| 2026-10-21 | 94.82 | 101.51 | 10.00 |
| 2026-10-22 | 95.80 | 99.99 | 10.00 |
| 2026-10-23 | 95.15 | 99.41 | 10.00 |
| 2026-10-24 | 96.65 | 97.99 | 10.00 |
| 2026-10-25 | 96.92 | 98.57 | 10.00 |
| 2026-10-26 | 99.27 | 97.38 | 10.00 |
| 2026-10-27 | 99.39 | 96.95 | 10.00 |
| 2026-10-28 | 99.55 | 98.24 | 10.00 |
| 2026-10-29 | 100.45 | 97.90 | 10.00 |
| 2026-10-30 | 102.06 | 98.57 | 10.00 |
| 2026-10-31 | 100.00 | 100.00 | 10.00 |

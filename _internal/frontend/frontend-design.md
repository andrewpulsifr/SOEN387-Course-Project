# Minimal demo frontend: consolidated grill findings

The owner accepted the historical-comparison scope and fixed-weight model during planning on 2026-11-15, authorized consolidation, and then confirmed the final readback and test seams. This canonical record was synthesized and published as [spec #21](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/21). A matching local copy is `frontend-spec.md`. The approved implementation breakdown is published as tickets [#22](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/22) through [#30](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/30); application implementation remains subsequent work. The parent spec stays outside the executable ticket queue.

## Record and evidence

| Classification | Meaning and source |
| --- | --- |
| Accepted decisions | The frontend, demo-launch, historical-comparison and verification decisions below; these supersede conflicting earlier interview answers. |
| Verified facts | Current code/contract constraints and separately identified prototype/numerical evidence. Prototype checks are not proof of the future application. |
| Superseded choices | One volatility-bar chart; the repeating daily-return preview; unchanged response schemas; the richer demo reproducing the original oracle's risk values. |
| Implementation requirements | Work and evidence still required to deliver these decisions through the real service. |

Supporting sources are [chart research](chart-comparison-research.md), [brand guidelines](brand-guidelines.md) and the [retained evidence register](evidence/README.md). The following scope, launch, workflow, history and branding sections record accepted decisions; the verification sections define work still required.

## Purpose and boundary

Build a small ClearFolio Shared Paper Portfolio workspace for the milestone demo. It covers proposal creation/read, scenario request/read, explicit commit, authorization failures, idempotent replay and stale-analysis recovery. The existing deterministic concurrency/unsafe-control harness remains a terminal demonstration.

This revises the custom-client deferral in spec #1 and the milestone documents. The six operation URLs, error catalog, layers, authorization, synchronous 202-to-READY behavior, persistence and locking/idempotency rules remain authoritative. The scenario response is deliberately extended with optional persisted history: six operations does not mean an unchanged response schema. Retain Swagger UI at `/docs` and the curl fallback. During implementation update active descriptions that still defer the client. Supporting material stays under `_internal/`; runtime fixtures/assets must be packaged with the service, and submitted docs must not link to excluded supporting files.

Use plain HTML, CSS and JavaScript served by Flask at the same origin as the API. Page/asset routes are allowed; do not add login, identity/role lookup, proposal-list, security-catalog, ledger-list, editing, deletion or cancellation operations. Assets are bundled locally for offline runtime.

The approved tickets keep the workspace HTML, CSS and JavaScript in top-level `frontend/`, with backend Python responsibilities separate and thin same-origin Flask serving/bootstrap. `_internal/frontend/` retains planning and prototype evidence only; runtime code must not load assets or fixtures from this excluded directory. The implementation handoff and ticket dependencies are recorded in [the stage plan](../docs/stage-plan.md#frontend-follow-up--2026-11-15).

## Launch and demo identities

- Provide one Python launch command that starts a dedicated, named demo Compose project, waits for readiness, prepares the seeded demo identities and prints/opens the correct page. A nonopening option supports headless verification.
- Both API and database host ports must avoid collisions with existing stacks. Discover the launched project's API binding; do not assume that a healthy listener on port 8000 belongs to it.
- The dedicated project has its own persistent database volume. Normal launches preserve its state. An explicit `--fresh` resets only that demo project's data. Never reset the existing project or rewrite its `.env` as a side effect.
- Keep online preparation (building/pulling images and installing test dependencies/browser) documented separately from the normal offline rehearsal. Normal offline launch uses prepared local artifacts.
- Demo mode is explicit and defaults off. Its credential-bearing page is published on host loopback only. It provides a fixed allowlist of the eight seeded identities, plus an Unauthenticated selector option. The page visitor can act as those demo identities; this is a local demonstration facility, not a login mechanism.
- Signing stays server-side. Mint fixed one-hour demo tokens during launch/startup, not in response to arbitrary HTTP subjects. Do not expose the signing secret or add a mint/login HTTP endpoint. Supply runtime tokens only to the explicitly enabled demo page, with no-store caching; do not put token files under public static assets or source control.
- Hold prepared tokens in startup memory. Rerunning the launcher recreates only the dedicated demo API and refreshes credentials, preserving its database; reloading receives them. Explain expiry/reload recovery visibly.
- Tokens are not written to persistent browser storage, logs, screenshots or evidence reports. Only harmless remembered IDs/selections need survive a reload.

## Flow and controls

Use one proposal-centered working sheet, informed by GitHub's PR detail and merge-readiness pattern. This is a UX analogy, not a copy of GitHub states or approval policy.

**Create/open → inspect saved trade → analyze → review comparison → commit → verify receipt.**

| Area | Required controls and result |
| --- | --- |
| Session | Independent Group 1/2 and identity selectors. Changing either reloads under the chosen credentials; do not silently change the group to match an identity. |
| Portfolio | Refresh portfolio. Display persisted CAD cash, whole-share holdings and live version; handle no holdings explicitly. |
| Draft | BUY/SELL, A/B/C and positive whole-share quantity; Create proposal. Open the returned saved proposal. A draft does not change/reserve portfolio balances. |
| Proposal | Open by ID; remembered-proposal selector labelled Opened in this tab; Refresh proposal. Display immutable terms, DRAFT/COMMITTED and original draft version. |
| Scenario | Analyze proposal/Analyze again; historical scenario selector; Refresh scenario. Select the scenario actually returned by creation and follow its status URL. Show all summaries returned by the proposal read. |
| Approval | Commit proposal, bound to the displayed scenario and analyzed version. State the approver requirement but permit a member's attempt so the backend's real 403 is demonstrated. |
| Recovery | Retry/replay last commit uses the frozen original request. Fresh analysis after a stale conflict requires a new deliberate commit and a new key. |
| Details | Expand request/result/audit details; open the existing API docs. Do not expose bearer tokens in the disclosure. |

The next-step summary is derived from real loaded state: analysis needed, comparison ready, known stale analysis or committed. It is advisory. A matching last-loaded version is not a guarantee that another request has not changed the portfolio. Server checks remain decisive. DRAFT still means unresolved even when its scenario is READY; do not add Mark ready, APPROVED, REVIEWED, reviewer counts or a separate approval operation.

A fresh demo starts as the Group 1 member with BUY 1 B prefilled. Inputs remain editable, including SELL. A subsequent launch shows actual persisted data. The richer demo uses its own independently checked values, not the original fixture's oracle numbers.

## Review and receipt

- Show Current and Proposed tables for cash, total value, holdings, weights, mean daily return and full-window sample volatility, alongside two date-aligned views: hypothetical growth of 100 and rolling 20-observation daily volatility.
- Preserve CAD strings at two decimal places. Risk figures remain historical daily decimals, not forecasts, percentages or annualized values. Keep raw values in audit details and use readable display rounding.
- Clearly distinguish the live portfolio version from the selected scenario's analyzed version. The scenario's Current view is a preserved historical snapshot, not the refreshed portfolio card.
- Display valuation date, observation date range/count, fixture version, calculation version and units in the audit disclosure.
- The final commit area names the proposal, selected scenario and reviewed version that will be sent. No automatic reanalysis-and-commit or approval queue.
- After success, show transaction ID, proposal ID, resulting version, cash and holdings from the response, then refresh portfolio and proposal through their GET operations. Keep the receipt distinct from later live state. COMMITTED proposals keep historical scenarios readable but do not offer a fresh analysis/commit action; exact replay remains available.

## Historical model, fixture and response decisions

1. **Fixed-weight analytical comparison.** Apply the scenario's final valuation-date weights to every security's observed daily return; cash contributes zero. Start growth at 100 and geometrically compound those portfolio returns. This is hypothetical cost-free daily rebalancing with fractional analytical positions, not the whole-share ledger after one buy-and-hold execution. Preserve the existing mean/full-window sample-volatility conventions. Show observed trade-offs without forecasts or a forced proposed winner.
2. **Rolling risk.** Use exactly 20 trailing portfolio-return observations and sample denominator 19. Keep daily-decimal units and distinguish this series from full-60-return volatility, whose denominator remains 59. The index is not CAD. Do not annualize or mix index and volatility on a dual axis.
3. **Versioned demo data.** Preserve `prices-v1.json`, its normal default and its independent oracle tests. Explicitly configure the dedicated demo with **`prices-demo-v2`**, whose authoritative reviewed prices are retained in `evidence/prices-demo-v2.json`. Copy that content into packaged service assets during implementation; never load an excluded `_internal/` file at runtime or generate a new favorable path on startup. The version name promotes the reviewed preview; only its version label differs from the retained raw source.
4. **Same historical basis.** Both allocations use the same 61 aligned positive cent-exact prices, September 1–October 31, 2026, and final A100/B100/C10. Seed balances/whole-share execution prices remain consistent while demo risk values change. Both analysis and execution use the service's explicitly selected fixture. Keep fixture selection stable within the persistent demo project and retain each historical scenario's original provenance.
5. **Server calculation and persistence.** Reuse/extract the existing pure fixed-weight return sequence for summaries and history. Compute growth and rolling statistics server-side and persist them atomically with the READY scenario result. The browser formats/plots; it does not recreate weighting, compounding or rolling financial calculations.
6. **Explicit contract extension.** Update OpenAPI first. Optional `history` carries one paired ordered date sequence, Current/Proposed growth indices and nullable rolling daily volatilities, plus method/version, base-100, fixed-weight/rebalancing and 20-observation/sample-variance metadata. The enclosing proposal, portfolio version, fixture and calculation provenance remain authoritative. Newly created READY scenarios under either supported fixture include complete history. Existing JSONB results can hold it without inherently adding a SQL migration.
7. **Dates and warm-up.** There are 61 growth positions, including September 1 at 100, and 60 returns dated September 2–October 31. Rolling volatility is unavailable at the initial position and first 19 return dates: 20 null positions through September 20, then 41 estimates beginning September 21. The final window contains October 12–31 returns. These synthetic dates include weekends: say 20 observations, not real trading sessions.
8. **Read stored evidence.** GET never recalculates, enriches or backfills an older snapshot, or substitutes the configured fixture/live portfolio weights. Switching historical scenarios loads their own histories. A legacy READY scenario may omit history: show **Historical chart unavailable**, keep its original tables/provenance and preserve its existing commit eligibility. Missing optional history alone is not a new Commit blocker. Present-but-malformed history is an invalid response, not permission to substitute another dataset.
9. **Plotting and access.** Use Pine for Current and Copper for Proposed in both views, consistent dates, stable domains and readable labels. Growth has its own index scale containing both series; volatility starts at zero. Provide keyboard-readable date/value access and an accessible HTML equivalent. Prototype legend/date-inspector controls are not automatically production requirements; every control actually introduced must join the acceptance inventory. Bundle all actual runtime assets locally.

Out of scope additions include a live price provider, buy-and-hold analysis, costs, return forecasts, new proposal states/reviewer workflows, automatic acceptance and an approval queue.

## Browser state and failure handling

- Active identity, selections and remembered proposal IDs are per tab, with IDs scoped by group. Tabs must not silently change each other's identity or reviewed scenario. Label remembered IDs as local, never all proposals.
- Clear protected rendered data when the context changes or access fails. Re-fetch proposal/scenario details under the new identity before showing them. A remembered ID is only an untrusted lookup candidate.
- Abort obsolete requests where possible and reject late responses from an earlier identity/group/proposal context before rendering. This applies to tables, chart, errors, receipt and readiness summary.
- Disable mutation submission while its request is in flight. Do not blindly retry proposal/scenario POSTs: only commit has idempotency protection.
- Freeze commit group, method, proposal path, serialized body and key. A lost response means Outcome unknown, not a confirmed failure; offer the exact retry, never a new key for the same uncertain attempt.
- Preserve a stored business failure when replayed. Once the user repairs stale analysis and explicitly starts a fresh approval, generate a new key. Do not silently substitute the refreshed portfolio version into an old approval.
- Show actual 401/403/404 and business errors with readable explanations. Clear unauthorized data rather than leaving a previous user's portfolio on screen.
- Clear an old result when selecting a different proposal/scenario. Non-READY, missing or invalid scenario results disable Commit and do not retain a chart that appears to belong to the new selection; valid omission of optional history follows the legacy rule above. The real milestone service produces READY. Test contract-valid non-READY rendering through focused response controls without adding a worker or broadening the async lifecycle. Do not simulate processing delays in the demo.

## Branding and layout

Follow `_internal/frontend/brand-guidelines.md`: Paper `#F4F0E6`, Surface `#FFFDFA`, Ink `#24271F`, Muted `#62665B`, Pine `#304B3C`, Copper `#A74B30`, decorative Rule `#C9C9B9`. Use the ClearFolio wordmark with its Shared Paper Portfolio descriptor, restrained serif headings, clear system sans-serif controls and aligned/tabular figures.

Use one working sheet with flat surfaces, ruled sections, a compact masthead and a deliberate final commit area. Provide keyboard operation, visible focus, labelled fields, readable errors and a stacked layout for narrower windows. Chromium is the only required browser. The brand guide sets the two aligned views' series colors, separate stable scales, labels and accessible HTML equivalent. Prototype runtime/library choices do not introduce an external production dependency.

## Verified facts and present evidence

| Evidence | Established | Still required for acceptance |
| --- | --- | --- |
| Current contract/service | Six operations; aggregate scenario metrics have no dated history; undeclared fields are prohibited; results use JSONB. | Implement and validate the declared extension through real scenario POST/GET. |
| Original fixture/oracle | Alternating prices explain the rejected repeating return line and constant rolling volatility. | Preserve its default/regression tests separately from richer demo expectations. |
| Independent richer-fixture oracle | Exact-rational calculations for Current, BUY 1 B, BUY 1 A and SELL 1 A; see the retained evidence register. | Actual history/summary results match independent expected values. |
| Chart prototype | Precomputed BUY 1 B data, two chart payloads, rendering, four series toggles, keyboard/value inspection, descriptions and fixed domains; screenshot retained. | Real scenario data, persistence, offline assets and every actual application control still require browser proof. |
| Prototype limitations | No machine-readable browser trace retained. BUY 1 A/SELL are numerical cases, not browser-tested variants. The preview imports a remote runtime. | Do not count this as live application or offline acceptance. |
| Earlier test baseline | 534 tests passed before later repository changes; later journal entries record other runs. | Run the full current suite before a closing implementation commit; an old run is not current proof. |

## Required verification contract

The spec and ticket must agree on the public test boundary: **actual Chromium controls → real HTTP routes → disposable PostgreSQL**. Existing API tests and HTML inspection are not substitutes for this boundary.

1. Provision Python Playwright and Chromium with a repeatable documented setup, including anything the headless implementing agent needs. Prove that the agent can launch and drive the actual app. Do not rely on Codex-only computer tools being available to a Claude ticket process.
2. Maintain a complete inventory of every new button, form, selector, disclosure and link. For each, state prerequisites, action, expected visible result, HTTP request/outcome and resulting persisted state where applicable. Cover disabled/loading states and recovery as well as a successful click. Any added control extends this inventory.
3. Exercise the richer-demo Group 1 BUY 1 B flow against its independent expected values, BUY 1 A increased risk, SELL 1 A to cash, open/refresh and historical scenario selection, all identity/group changes, actual 401/403/404, invalid quantities, insufficient cash/shares, replay and two-tab stale recovery. Preserve the original v1 oracle regression separately; do not expect the new demo to reproduce its numbers.
4. Prove that a commit updates portfolio/proposal and creates exactly one ledger transaction. Prove that replay and rejected attempts create no extra trade or balance/version change. Observe the real response and assert visible values rather than simply waiting for a selector.
5. Exercise duplicate submission, delayed prior-context responses and an ambiguous commit result. The uncertain-result test must cover a request that really reached and committed on the server, with the response withheld/lost before the browser can confirm it, followed by exact replay and a one-trade assertion. Targeted network control may test these failure states; the main workflow must not use a fake API.
6. Inspect rendered screenshots of the main review, chart, receipt and stale/error states. Check browser console and network evidence for unexpected errors and external asset requests; distinguish expected error-demo responses. Inspect zero/nonzero chart values and a narrower layout. Passing a generated title/page-load test or a commented-out scaffold does not count.
7. Smoke-test the real launcher at its discovered origin, including fresh isolated seed, credential preparation, reload/expiry recovery and preserved demo state. Demonstrate that another project's database is unchanged. Keep browser-suite data disposable and never reset the ordinary demo/database as test setup.
8. Report exact commands, browser/runtime versions, control coverage, meaningful assertions and screenshots. Redact credentials from evidence. Missing dependencies/browser access must fail explicitly, never silently skip required tests or be replaced by code inspection. Keep `python3 -m pytest` green; the restart-durability script remains standalone.

The appropriate skill flow from the ask-matt audit is `/implement` using `/tdd` at this agreed boundary, a behavioral-proof review with `/audit-tests`, then both Standards and Spec axes of `/code-review`. Use `/diagnosing-bugs` for failing interactions. `senior-qa` is a reference for E2E patterns, not a React scaffold for this Flask client. The installed `browser-automation` skill explicitly excludes E2E testing; the absent `playwright-pro` skill is not a prerequisite if the actual browser runtime and tests are supplied.

## Acceptance traceability

Carry every applicable row into spec user stories and ticket acceptance criteria. All rows below are still required implementation evidence; prototype checks do not mark them complete. The primary boundary is **actual Chromium controls → real HTTP routes → disposable PostgreSQL**, supplemented by independent pure-math checks.

| Finding | Accepted decision | User story | Acceptance criterion | Verification |
| --- | --- | --- | --- | --- |
| F01: Raw daily returns hid the decision | Compare growth and rolling risk on one historical basis | As a member, I want to compare return and variability over time so I can review a trade's trade-offs. | Two date-aligned Current/Proposed views and the summary tables show the selected persisted scenario. | Browser-visible points/readouts match real scenario JSON and independent expected values. |
| F02: API has no history | Extend the result, retain six URLs | As a client, I want documented historical values so I can plot without recreating financial rules. | OpenAPI declares optional history, paired ordered points and method/window/units; new READY results include it. | Schema conformance through real scenario POST/GET and pure calculation checks; no extra domain operation. |
| F03: Data must support changing conditions | Dedicated immutable demo fixture; retain original default/oracle | As a presenter, I want reproducible nonrepeating prices so the demo shows changing conditions. | Reviewed demo prices are packaged locally; 61 aligned cent-exact prices/security, final A100/B100/C10; normal default remains v1. | Fixture identity/content checks, isolated default/demo startup and original oracle regressions. |
| F04: Fixed weights differ from holding shares | Label the analytical model explicitly | As a reviewer, I want the assumptions so I do not mistake the comparison for ledger performance. | Growth starts at 100 and chains the same fixed-weight returns as summaries; method states hypothetical daily rebalancing, fractional analytical positions and no costs. | Independent recurrence/summary checks and browser method/units disclosure. |
| F05: BUY 1 B has independent expected values | Verify the reviewed demo's own result | As a member, I want an auditable example so I can trust the comparison. | Current/Proposed final indices approximately 102.036755058904065 / 104.125265433358144; full-window volatilities 0.010113493402141266 / 0.007443222649164830; absolute numerical error at most 1e-12. | Independent oracle plus actual API/browser agreement; display rounding checked separately. |
| F06: A proposal can increase risk | Do not enforce a proposed winner | As an approver, I want increased exposure to appear as higher risk so I can judge an unattractive trade. | BUY 1 A has twice Current's daily mean and both sample volatilities; final index approximately 103.487529752664804. | Pure oracle and browser review of this real proposal/scenario. |
| F07: Cash is a valid zero | Preserve observed zeros | As a member, I want an all-cash comparison so I can see the cost of removing exposure. | SELL 1 A has proposed index 100 throughout, zero mean/full-window volatility and zero rolling volatility after warm-up. | Real SELL scenario/browser values; no missing-data substitution or invented positive mark. |
| F08: Rolling is not full-window volatility | Twenty returns, sample denominator 19 and true gaps | As a reviewer, I want clear windows so I compare the intended measures. | Initial point plus first 19 return dates have null rolling values; first valid September 21, 41 estimates; last window October 12–31. BUY 1 B last rolling values approximately 0.007113086078511442 / 0.005460746598806510. | Independent windows, schema null handling and browser gaps/labels. |
| F09: Evidence must remain historical | Persist once and return stored results | As an approver, I want old analyses preserved so I can review what was considered. | Portfolio changes/restart do not recompute history or alter its parent provenance. Historical selection shows each scenario's own data. | Persist/readback checks and real browser switching; keep the standalone durability workflow separate. |
| F10: Optionality supports legacy results | Missing history is valid; malformed data is not | As a reviewer, I want older READY scenarios to remain usable so charts do not remove existing capabilities. | Absent history shows Historical chart unavailable with original tables and no new Commit restriction. Invalid/non-READY/missing responses clear obsolete plots and follow their separate states. | Legacy HTTP results and browser transitions; targeted contract-valid non-READY/malformed-response controls. |
| F11: All actions need proof | Maintain a complete control inventory | As a presenter, I want every control exercised so the demo has no dead buttons. | Inventory each button, form, selector, link, disclosure and chart interaction with prerequisites, action, visible outcome, HTTP outcome and persisted effect. Added controls extend it. | Execute every inventory row in Chromium; failures or missing browser access fail verification, never silently skip. |
| F12: Drafting must not trade | Show saved terms before analysis | As a member, I want to draft BUY/SELL without reserving balances so the group can consider it. | Positive whole shares save/read; invalid input is explained; balances/version stay unchanged until Commit. | Real form/create/open/refresh actions with API readback and unchanged portfolio state. |
| F13: READY is real service behavior | Follow the returned status URL | As a member, I want the requested scenario displayed so I review the intended result. | Creation's 202 ID/status URL selects its READY result; analysis/refresh/history selection work; infeasible trades show real 409s. | HTTP-backed browser flow, not a fake main API or staged processing animation. |
| F14: Identity labels are not permissions | Real authorization and independent selectors | As a demonstrator, I want to switch roles/groups so I can show access boundaries. | Unauthenticated 401, member Commit 403 and outsider/cross-group 404 are visible; old protected views do not survive access failure. | Browser selector/actions with real backend verdicts and no unauthorized mutation. |
| F15: Late responses can mix/leak state | Per-tab context and guarded rendering | As a reviewer, I want my selected context preserved so old requests cannot replace it. | Tabs keep independent identities/selections; remembered IDs are group-scoped lookup candidates; old-context responses never render. | Two tabs, reload/open and deliberately delayed response completion after context changes. |
| F16: Commit is explicit and atomic | Bind the reviewed proposal/scenario/version | As an approver, I want the accepted trade and result identified so I know what changed. | One successful Commit writes one ledger transaction, changes cash/holdings, increments version and marks COMMITTED; receipt remains distinct from later live state. | Actual click, response-schema check, portfolio/proposal readback and ledger count/reconciliation. |
| F17: Retries can duplicate execution | Freeze request/key and expose uncertainty | As an approver, I want a lost-response retry to resolve the original attempt so it never trades twice. | Suppress duplicate submissions; a response lost after real server commit shows Outcome unknown; exact retry returns the saved transaction; changed request/same key is rejected. | Browser-controlled lost response after actual execution, exact request replay and one-trade DB assertion. |
| F18: Old approval must not become new approval | Fresh analysis, review and key after conflict | As an approver, I want changed state to trigger renewed review so I do not approve obsolete analysis. | Tab B commits; Tab A sends its reviewed old version and shows the real conflict. Analyze again updates comparison; only another deliberate Commit sends the new version/key. | Two real tabs against the same disposable DB, including stored-failure replay. |
| F19: Launch must be isolated/repeatable | One command, dedicated project and prepared identities | As a presenter, I want a repeatable launch so rehearsals do not damage existing data. | Correct discovered origin, automatic profiles, default persistence, demo-only fresh reset and expiry/credential refresh; ordinary project unchanged. | Launcher smoke, actual page actions and before/after project data comparison. |
| F20: A preview is not offline app proof | Bundle assets and inspect actual rendering | As a presenter, I want readable branded views offline so I can demonstrate without network access. | Views/tables/receipt/errors/focus fit desktop/narrow layout; values are accessible without color/hover; no external asset request during rehearsal. | Inspected Chromium screenshots, keyboard/date-value checks, console/network evidence and offline launch. |
| F21: Browser checks must not replace service evidence | Preserve full suite and DoD | As the owner, I want a verifiable change so the client does not weaken the service. | Current pytest passes; required review/class alignment/journal steps complete; ten existing DoD checks remain; restart harness stays standalone. | Exact current commands/results/browser versions and review evidence before the ticket's closing commit. |

Expected values are recorded in `evidence/independent-history-oracle.md` and must not be regenerated using the production calculation being tested. Tables/tooltips may round for display; compare unrounded values at the stated tolerance and check visible rounding separately.

## Final readback and synthesis handoff

The owner confirmed the final readback: accepted historical pair/model, optional server-persisted response extension, reviewed demo fixture versus unchanged original oracle, existing frontend/launcher scope and actual-browser/pure-math seams. Shared understanding is confirmed for `/to-spec` synthesis and publication.

`/to-spec` synthesized the confirmed conversation and this record into published spec #21, with Problem Statement, Solution, 68 numbered User Stories, Implementation Decisions, Testing Decisions, Out of Scope and Further Notes. The published body includes the full reviewed fixture table, numerical expectations and browser setup/acceptance requirements, so it does not depend on unpublished preview artifacts or this chat. The owner approved nine implementation slices, now published as #22–#30 with native blocking links. Each self-contained ticket carries its behavior, applicable course references and browser acceptance requirements; #23 includes the normative reviewed fixture and historical response/calculation semantics. The next phase is the owner-started sequential Claude driver, beginning with #22.

## Course references and delivery

The spec and implementation tickets are GitHub Issues under the repository's tracker rules. Each implementation ticket is self-contained, including its decisions, controls, accepted test boundary, setup commands, error/recovery semantics, references and completion evidence. Do not require the implementing agent to reconstruct this interview or read the full stage plan.

| Course basis | Application and deliberate adaptation |
| --- | --- |
| Ch. 2 §2.6-2.8; Ch. 3 §3.6-3.7 | Update strict OpenAPI schemas first with optional persisted history/legacy behavior while retaining six URLs; browser checks extend conformance to actual controls. |
| Ch. 3 §3.2-3.4; ADR-0005 | Preserve exact-byte commit replay, including stored failures; UI retry/recovery reflects durable backend semantics. |
| Proposal p3 §6; ADR-0002 | Follow the 202 status URL while showing real READY results; no worker or simulated async behavior is added. |
| Ch. 5 §5.3, §5.5 | Shared pure fixed-weight server calculations produce summaries/history with independent numerical tests; browser plotting/formatting does not duplicate financial rules. |
| Ch. 6 §6.8-6.9 | Preserve migrations, default fixture and durable snapshots; existing JSONB can hold additional results without inherently adding a migration; isolate demo/test databases. |
| Ch. 7 §7.1.3-7.1.4; ADR-0003, ADR-0006 | Keep reviewed versions explicit and require renewed analysis/approval after conflicts; terminal race evidence remains. |
| Ch. 8 §8.2-8.5; ADR-0004 | Fixed local demo credentials simplify rehearsal; real bearer verification and current database authorization remain in force. |

Exact course locators/adaptations are in `_internal/course/course-references.md`; ticket runs follow `docs/agents/class-alignment.md` and the applicable implementer runbook. The existing ten definition-of-done checks remain applicable; add the new browser evidence without weakening those checks. The implementation ticket must require the full suite before its closing commit, both review axes, required journal entries and the existing ownership/commit/push rules.

Research: [GitHub PR workflow](https://docs.github.com/en/pull-requests/get-started/about-pull-requests), [protected branch freshness policies](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches), [Python Playwright setup](https://playwright.dev/python/docs/intro). Brand research and contrast sources are in `_internal/frontend/brand-guidelines.md`.

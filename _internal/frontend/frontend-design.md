# Minimal demo frontend: grill outcome

This records the frontend decisions from the owner interview on 2026-11-15 and is the input to the next spec and self-contained implementation ticket. Final shared-understanding confirmation is still pending. No application implementation is included in this document.

## Purpose and boundary

Build a small ClearFolio Shared Paper Portfolio workspace for the milestone demo. It covers proposal creation/read, scenario request/read, explicit commit, authorization failures, idempotent replay and stale-analysis recovery. The existing deterministic concurrency/unsafe-control harness remains a terminal demonstration.

This explicitly revises the custom-client deferral in spec #1 and the milestone documents. The six domain operations, error catalog, layers, authorization, synchronous 202-to-READY scenario behavior, persistence and locking/idempotency rules remain authoritative. Retain Swagger UI at `/docs` and the curl fallback. Update the README, milestone brief, demo script and other active scope descriptions when the frontend is implemented, so they stop saying the custom client is deferred.

Use plain HTML, CSS and JavaScript served by Flask at the same origin as the API. Page/asset routes are allowed; do not add login, identity/role lookup, proposal-list, security-catalog, ledger-list, editing, deletion or cancellation operations. Assets are bundled locally for offline runtime.

## Launch and demo identities

- Provide one Python launch command that starts a dedicated, named demo Compose project, waits for readiness, prepares the seeded demo identities and prints/opens the correct page. A nonopening option supports headless verification.
- Both API and database host ports must avoid collisions with existing stacks. Discover the launched project's API binding; do not assume that a healthy listener on port 8000 belongs to it.
- The dedicated project has its own persistent database volume. Normal launches preserve its state. An explicit `--fresh` resets only that demo project's data. Never reset the existing project or rewrite its `.env` as a side effect.
- Keep online preparation (building/pulling images and installing test dependencies/browser) documented separately from the normal offline rehearsal. Normal offline launch uses prepared local artifacts.
- Demo mode is explicit and defaults off. Its credential-bearing page is published on host loopback only. It provides a fixed allowlist of the eight seeded identities, plus an Unauthenticated selector option. The page visitor can act as those demo identities; this is a local demonstration facility, not a login mechanism.
- Signing stays server-side. Mint fixed one-hour demo tokens during launch/startup, not in response to arbitrary HTTP subjects. Do not expose the signing secret or add a mint/login HTTP endpoint. Supply runtime tokens only to the explicitly enabled demo page, with no-store caching; do not put token files under public static assets or source control.
- Rerunning the launcher refreshes demo credentials; reloading the page obtains them. If tokens are retained in startup memory, recreate only the dedicated demo API, preserving its database. Explain expiry/reload recovery visibly.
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

A fresh demo starts as the Group 1 member with BUY 1 B prefilled. Inputs remain editable, including SELL. A normal subsequent launch shows actual persisted data, not assumed seed balances.

## Review and receipt

- Show Current and Proposed tables for cash, total value, holdings, weights, mean daily return and sample volatility. Use a single horizontal Current/Proposed daily-volatility chart.
- Preserve CAD strings at two decimal places. Risk figures remain historical daily decimals, not forecasts, percentages or annualized values. Keep raw values in audit details and use readable display rounding.
- Clearly distinguish the live portfolio version from the selected scenario's analyzed version. The scenario's Current view is a preserved historical snapshot, not the refreshed portfolio card.
- Display valuation date, observation date range/count, fixture version, calculation version and units in the audit disclosure.
- The final commit area names the proposal, selected scenario and reviewed version that will be sent. No automatic reanalysis-and-commit or approval queue.
- After success, show transaction ID, proposal ID, resulting version, cash and holdings from the response, then refresh portfolio and proposal through their GET operations. Keep the receipt distinct from later live state. COMMITTED proposals keep historical scenarios readable but do not offer a fresh analysis/commit action; exact replay remains available.

## Browser state and failure handling

- Active identity, selections and remembered proposal IDs are per tab, with IDs scoped by group. Tabs must not silently change each other's identity or reviewed scenario. Label remembered IDs as local, never all proposals.
- Clear protected rendered data when the context changes or access fails. Re-fetch proposal/scenario details under the new identity before showing them. A remembered ID is only an untrusted lookup candidate.
- Abort obsolete requests where possible and reject late responses from an earlier identity/group/proposal context before rendering. This applies to tables, chart, errors, receipt and readiness summary.
- Disable mutation submission while its request is in flight. Do not blindly retry proposal/scenario POSTs: only commit has idempotency protection.
- Freeze commit group, method, proposal path, serialized body and key. A lost response means Outcome unknown, not a confirmed failure; offer the exact retry, never a new key for the same uncertain attempt.
- Preserve a stored business failure when replayed. Once the user repairs stale analysis and explicitly starts a fresh approval, generate a new key. Do not silently substitute the refreshed portfolio version into an old approval.
- Show actual 401/403/404 and business errors with readable explanations. Clear unauthorized data rather than leaving a previous user's portfolio on screen.
- Clear an old result when selecting a different proposal/scenario. Non-READY, missing or invalid scenario results disable Commit and do not retain a chart that appears to belong to the new selection. The milestone produces READY on first poll; do not simulate processing delays.

## Branding and layout

Follow `_internal/frontend/brand-guidelines.md`: Paper `#F4F0E6`, Surface `#FFFDFA`, Ink `#24271F`, Muted `#62665B`, Pine `#304B3C`, Copper `#A74B30`, decorative Rule `#C9C9B9`. Use the ClearFolio wordmark with its Shared Paper Portfolio descriptor, restrained serif headings, clear system sans-serif controls and aligned/tabular figures.

Use one working sheet with flat surfaces, ruled sections, a compact masthead and a deliberate final commit area. Provide keyboard operation, visible focus, labelled fields, readable errors and a stacked layout for narrower windows. Chromium is the only required browser. The brand guide sets the single chart's colors, shared zero-origin scale, direct labels and accessible HTML equivalent.

## Required verification contract

The spec and ticket must agree on the public test boundary: **actual Chromium controls → real HTTP routes → disposable PostgreSQL**. Existing API tests and HTML inspection are not substitutes for this boundary.

1. Provision Python Playwright and Chromium with a repeatable documented setup, including anything the headless implementing agent needs. Prove that the agent can launch and drive the actual app. Do not rely on Codex-only computer tools being available to a Claude ticket process.
2. Maintain a complete inventory of every new button, form, selector, disclosure and link. For each, state prerequisites, action, expected visible result, HTTP request/outcome and resulting persisted state where applicable. Cover disabled/loading states and recovery as well as a successful click. Any added control extends this inventory.
3. Exercise the full Group 1 BUY 1 B flow and oracle display; a SELL flow; open/refresh and historical scenario selection; all identity/group changes; actual 401/403/404; invalid quantities; insufficient cash/shares; ordinary replay; and a two-tab stale conflict followed by fresh analysis, review and commit.
4. Prove that a commit updates portfolio/proposal and creates exactly one ledger transaction. Prove that replay and rejected attempts create no extra trade or balance/version change. Observe the real response and assert visible values rather than simply waiting for a selector.
5. Exercise duplicate submission, delayed prior-context responses and an ambiguous commit result. The uncertain-result test must cover a request that really reached and committed on the server, with the response withheld/lost before the browser can confirm it, followed by exact replay and a one-trade assertion. Targeted network control may test these failure states; the main workflow must not use a fake API.
6. Inspect rendered screenshots of the main review, chart, receipt and stale/error states. Check browser console and network evidence for unexpected errors and external asset requests; distinguish expected error-demo responses. Inspect zero/nonzero chart values and a narrower layout. Passing a generated title/page-load test or a commented-out scaffold does not count.
7. Smoke-test the real launcher at its discovered origin, including fresh isolated seed, credential preparation, reload/expiry recovery and preserved demo state. Demonstrate that another project's database is unchanged. Keep browser-suite data disposable and never reset the ordinary demo/database as test setup.
8. Report exact commands, browser/runtime versions, control coverage, meaningful assertions and screenshots. Redact credentials from evidence. Missing dependencies/browser access must fail explicitly, never silently skip required tests or be replaced by code inspection. Keep `python3 -m pytest` green; the restart-durability script remains standalone.

The appropriate skill flow from the ask-matt audit is `/implement` using `/tdd` at this agreed boundary, a behavioral-proof review with `/audit-tests`, then both Standards and Spec axes of `/code-review`. Use `/diagnosing-bugs` for failing interactions. `senior-qa` is a reference for E2E patterns, not a React scaffold for this Flask client. The installed `browser-automation` skill explicitly excludes E2E testing; the absent `playwright-pro` skill is not a prerequisite if the actual browser runtime and tests are supplied.

## Course references and delivery

The eventual spec and ticket are GitHub Issues under the repository's tracker rules. The implementation ticket must be self-contained, including decisions, controls, accepted test boundary, setup commands, error/recovery semantics, references and completion evidence. Do not require the implementing agent to reconstruct this interview or read the full stage plan.

| Course basis | Application and deliberate adaptation |
| --- | --- |
| Ch. 2 §2.6-2.8; Ch. 3 §3.6 | The existing OpenAPI schemas/error catalog drive a human-facing client; browser checks extend HTTP conformance to actual controls. |
| Ch. 3 §3.2-3.4; ADR-0005 | Preserve exact-byte commit replay, including stored failures; UI retry/recovery reflects durable backend semantics. |
| Proposal p3 §6; ADR-0002 | Follow the 202 status URL while showing real READY results; no worker or simulated async behavior is added. |
| Ch. 5 §5.3, §5.5 | A thin presentation layer calls existing services through HTTP; risk and trade rules are not duplicated in JavaScript. |
| Ch. 6 §6.8-6.9 | Preserve persistence and migrations; isolate the repeatable demo and browser-test databases. |
| Ch. 7 §7.1.3-7.1.4; ADR-0003, ADR-0006 | Keep reviewed versions explicit and require renewed analysis/approval after conflicts; terminal race evidence remains. |
| Ch. 8 §8.2-8.5; ADR-0004 | Fixed local demo credentials simplify rehearsal; real bearer verification and current database authorization remain in force. |

Exact course locators/adaptations are in `_internal/course/course-references.md`; ticket runs follow `docs/agents/class-alignment.md` and the applicable implementer runbook. The existing ten definition-of-done checks remain applicable; add the new browser evidence without weakening those checks. The implementation ticket must require the full suite before its closing commit, both review axes, required journal entries and the existing ownership/commit/push rules.

Research: [GitHub PR workflow](https://docs.github.com/en/pull-requests/get-started/about-pull-requests), [protected branch freshness policies](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches), [Python Playwright setup](https://playwright.dev/python/docs/intro). Brand research and contrast sources are in `_internal/frontend/brand-guidelines.md`.

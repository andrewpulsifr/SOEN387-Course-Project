# Final phase: grill record

Stage record for the final-phase `/grill-with-docs` (stage plan, "Final grill and spec"). It starts from `main` at `f4dc8b4` on branch `grill/final` and grows one section per settled decision. Input: the grill prep in the project files (`clearfolio-final-prep/01-grill-prep.md`), which lists options only. Nothing below is a decision until the owner states it in the grill thread.

## Record and evidence

| Classification | Meaning and source |
| --- | --- |
| Accepted decisions | Owner answers in the grill, each journaled as a `D` entry citing `CP` and `CR`. |
| Verified facts | Contract, code and source facts checked during the grill, with the command or page that showed them. |
| Open questions | Decisions still on the frontier, in the prep doc's order. |

Accepted decisions not reopened: ADR-0001 to ADR-0006. ADR-0002 already names the worker, outbox and mock provider as Week 12 work, so the final design extends it rather than reopening it.

## Setup (2026-11-27)

- Skills: `grill-with-docs` loads `grilling` and `domain-modeling`; both were followed from the plugin skill files.
- Sources: every `<Notes>`, `<KB>` and `<Ref>` file in `docs/agents/course-sources.sha256` and the proposal were copied from `<Drive>` into the session, and `<A2>` was read at pin `971c1f4` from a fresh clone. `python3 scripts/course_source.py verify` printed nothing (all register hashes match), and the proposal hashes to `8a808bf4…`.
- Findings carried from the prep doc and rechecked:
  1. `Scenario` in `contracts/clearfolio-openapi.yaml` requires `valuationDate`, `dateRange`, `fixtureVersion`, `calculationVersion`, `observationCount` and `units` on every status, so a QUEUED, RUNNING or FAILED scenario must still fill them (raised at Q3 and Q8).
  2. `Scenario.units` already exists as a required constant, while proposal p2 promises that "Version 1 can add an optional metric unit field without changing existing response fields" (CP-32; raised at Q8).
  3. Outline p5 asks for "two or three slides on your product, its architecture, and the hardest problem you solved" (CP-23; raised at the wrap-up).

## Review workflow investigation (2026-11-27)

The owner added frontend feedback to the grill: the final UI should show a realistic end-to-end review from the perspective of each person, and proposed the rule "a reviewer approves or requests changes, and the author performs the final apply after approval". This section records the facts; nothing in it is decided.

### What each role can do today (verified facts)

| Role (seeded per group) | Can do | Cannot do | Sees in the workspace |
| --- | --- | --- | --- |
| Member (`g1-member`) | Read portfolio, proposal and scenario; draft a proposal; request a scenario | Commit: 403 | The same single working sheet as everyone. Commit is clickable so the real 403 shows |
| Approver (`g1-approver1`, `g1-approver2`) | Everything a member can, plus commit, which approves and applies in one action | Nothing extra is blocked. An approver may commit a proposal they drafted themselves | The same sheet. Commit succeeds when the scenario is READY and current |
| Outsider | Nothing in the group: 404 | Everything | Errors only; protected data is cleared |
| No token | Nothing: 401 | Everything | Errors only |

Sources: `memberships.role IN ('member','approver')` in migration 1; `docs/accepted-design.md` commit precedence (401, then 404 outsider, then 403 non-approver); `clearfolio/db/seed.py` subjects; `frontend/index.html` commit section ("Approver required … Any profile may select Commit proposal"). The `proposals` table records no author and `ledger_transactions` records no committer, so the service cannot tell who drafted or applied a change. Proposal terms are immutable (GLOSSARY, Proposal); a stale analysis is fixed by a new scenario, not by editing the proposal (ADR-0006).

### Which change already has a review flow

The proposal is the natural fit, and it already behaves like a pull request with the review and the merge fused: the member drafts (opens the change), requests analysis (the checks), the approver reads the comparison (the review) and commits (approve and merge in one step). The accepted frontend design (spec #21) already models the sheet on GitHub's PR page but says: "do not add Mark ready, APPROVED, REVIEWED, reviewer counts or a separate approval operation" and lists "new proposal states/reviewer workflows" as out of scope.

### GitHub pull request reference (official docs, 2026-11-27)

| GitHub behaviour | Quote | ClearFolio today | Fit |
| --- | --- | --- | --- |
| Review outcomes are Comment, Approve and Request changes | "Approve: Signals that the changes are ready to merge"; "Request changes: Flags feedback that the author should address before merging" ([reviews](https://docs.github.com/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/about-pull-request-reviews)) | No review record; commit is the only verdict | New concept |
| Authors cannot approve their own change | "Pull request authors cannot approve their own pull requests" ([approving](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/approving-a-pull-request-with-required-reviews)) | An approver can draft and commit alone; no author is stored | Good fit, small |
| Approval counts only from people with write access | "approved by the required number of reviewers with write permissions" ([protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)) | Only approvers may commit | Already matches (approver = write access) |
| Approval is required only when configured | "Repository administrators can require approvals before pull requests are merged" (reviews page) | Commit always needs the approver role | Stricter than GitHub's default |
| Request changes blocks only under a rule; anyone with write access can dismiss it | "purely informational and will not prevent merging unless a ruleset or classic branch protection rule is configured" (approving page); "anyone with write permissions … can dismiss the blocking review" (protected branches) | Nothing to block | New concept |
| A new push can dismiss approval (opt-in); the last pusher cannot approve (opt-in) | "dismiss stale pull request approvals when commits are pushed that affect the diff"; "the most recent reviewable push must be approved by someone other than the person who pushed it" (protected branches) | ADR-0006: a commit based on an older portfolio version is rejected; a fresh scenario and a fresh commit are needed | Already matches the stale-dismissal idea |
| Who may merge, and whether the author may merge after approval | Not stated on the pages read; owners and admins "can merge a pull request even if it hasn't received an approving review" (approving page) | The approver applies | The owner's "author applies" rule is a team convention, not a GitHub rule |
| Updating a change | The author pushes commits to the same pull request | Terms cannot change; the author drafts a new proposal, and only the analysis can be refreshed | Partial: "request changes" would mean "draft a new proposal" |

### GitHub merge and push permissions (follow-up for R2, 2026-11-27)

The owner asked for a closer look at who may merge or push to another person's pull request.

| Question | Official docs | Source |
| --- | --- | --- |
| Who may merge | Role grid, "Merge a pull request": Read no, Triage no, Write yes, Maintain yes, Admin yes. Nothing limits merging to the author | [Repository roles](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization) |
| Merge with no approval | "Merge pull requests on protected branches, even if there are no approving reviews" is Admin only; by default "the restrictions of a branch protection rule do not apply to people with admin permissions" unless "Do not allow bypassing the above settings" is on | Repository roles; [About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) |
| Push to another person's branch | Write can push to the repository's branches; on a fork only with "Allow edits from maintainers", which lets "anyone with push access to the upstream repository to make changes to your pull request" | Repository roles; [Allowing changes to a fork branch](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/working-with-forks/allowing-changes-to-a-pull-request-branch-created-from-a-fork) |
| Guard against a reviewer pushing then approving | Opt-in: "the most recent reviewable push must be approved by someone other than the person who pushed it", so "at least one other authorized reviewer has approved any changes"; stale reviews are kept, and "if you are concerned about pull requests being 'hijacked'… it is safer to dismiss stale reviews" | About protected branches |
| Best practice | No page calls self-merge, merging others' pull requests or pushing to others' branches good or bad. The only guidance is least privilege: "without giving people more access to the project than they need" | Repository roles |

Reading: the owner is right that write access lets a reviewer merge, or push to, another person's pull request. GitHub's default is permissive and leaves "the author merges" to team convention. Its opt-in guards target a narrower risk: the last person to change the work should not be its only approver. In ClearFolio, nobody can change another person's proposal terms. A reviewer can request a fresh scenario, but the service computes it (closer to rerunning checks or "Update branch" than to authoring), so that alone need not bar the reviewer from approving.

### Reuse, revise, replace (recommendation input, not decisions)

- Reuse: the single proposal sheet, the identity switcher, the stale-analysis recovery (already GitHub's stale dismissal), the approver role as "write access", the real 401/403/404 demonstrations.
- Revise: show the two perspectives explicitly (author: draft and analyze; approver: review the comparison and decide), and say who drafted the proposal.
- Replace: nothing is needed to meet the CP rows.

### Scope flags

The owner's rule as written would change all of these, each outside the agreed final-phase scope:

1. **Role and permission.** The author (often a member) would apply the trade. Proposal p3 §7 says "Only group approvers can commit a READY scenario"; p5 demos "commit with an approver"; DoD 4 tests a member's 403 on commit. Rank 1 source, so this needs an explicit owner call.
2. **New operations.** An approve / request-changes operation; proposal p2 lists six business operations. Additive, so backward compatible (CR-06), but new contract, routes, service and tests.
3. **New state.** A review record or new proposal states (APPROVED, CHANGES_REQUESTED); the accepted frontend design excluded both.
4. **Schema.** A migration 003 column for the proposal author and a review table.
5. **Revision.** "Request changes" has no edit to act on, because proposal terms are immutable.
6. **Course evidence.** None: CR-75 is a GAP; the closest taught idea is the service-layer item check (CR-26, Ch. 8 8.5 p7), so any rule here is ENG or INTERP.

## Decisions

### R1. Add a review step (D-0106, 2026-11-27)

The owner chose option C: proposals gain a review step. A reviewer approves or requests changes, and the author performs the final apply after approval. The assistant had suggested B (record the author; an author cannot commit their own proposal; no new operation). This supersedes the accepted frontend exclusion of reviewer workflows, new proposal states and a separate approval operation (spec #21). Its consequences for proposal p3 §7, p5 and DoD 4 are settled by R2. An ADR (next number 0007) is written once R2 to R4 fix its content.

### R2. Only the author applies, after a current approval from another approver (D-0107, 2026-11-27)

Owner's choice A, after the GitHub merge-permission follow-up. Only the proposal's author may commit it, and only with a current approval from an approver who is not the author. A non-author's commit returns 403; the author's commit without a current approval returns 409. The approver role becomes the review permission. This is a stricter policy than GitHub's default (any Write role may merge), encoded in the service (ENG; closest CR-26).

| Action | Who | When |
| --- | --- | --- |
| Draft a proposal | Any member (becomes its author) | Any time |
| Request a scenario | Any member | Proposal not committed |
| Approve or request changes | An approver who is not the author | Proposal not committed and at least one READY scenario (R4a) |
| Commit (final apply) | The author only | With a current approval (R4) and a READY, current scenario (ADR-0006) |

Consequences: the proposal records its author (migration 003); proposal p3 §7 is reread as "every commit needs an approver's approval" in the ADR and report; DoD 4's member 403 moves to approving and to committing another person's proposal; the race script adds an approval in setup, and the author sends the competing commits. GLOSSARY: Approver, Author, Member and Proposal commit updated.

### R3. Request changes is a blocking review with no edit (D-0108, 2026-11-27)

Owner's choice A. Request changes needs a short reason and blocks commit; there is no new proposal state and no edit operation. Each approver's latest review counts; commit needs at least one current approval and no outstanding change request. The author may refresh the analysis; if the terms are wrong, the author drafts a new proposal and the old one stays a blocked DRAFT (a limitation for the report). Demo: approver 1 requests changes, the author's commit gets 409, approver 1 approves, the author commits. GLOSSARY: Review added.

### R4. An approval attaches to the proposal and survives new scenarios (D-0109, 2026-11-27)

Owner's choice B (assistant suggested A, approval bound to one READY scenario). An approval attaches to the proposal and keeps counting across new scenarios and portfolio changes, as GitHub approvals survive new pushes by default. Commit still needs a READY scenario at the current portfolio version (ADR-0006, unchanged), so a stale author refreshes the analysis and commits without a new review. A change request stays in force until that approver reviews again. Report limitation: the author may commit numbers the reviewer did not see.

### R4a. Reviewing needs a READY scenario (D-0110, 2026-11-27)

Owner's choice A (assistant suggested C). Approving and requesting changes both need at least one READY scenario on the proposal; otherwise 409 `SCENARIO_NOT_READY`. The workspace unlocks the review actions once a READY analysis is shown.

ADR-0007 (D-0111) records R1 to R4a.

### R4b. Only the author may replay a commit key (D-0112, 2026-11-27)

Owner's choice A. Replay follows the commit rule: only the author, still a group member, may replay; anyone else gets 403, and the stored outcome returns unchanged. ADR-0007 supersedes the ADR-0005 sentence "any current approver in the group may replay the same request"; ADR-0005 itself is not edited. The DoD 3 replay test and the workspace replay button run as the author.

### R5. Add an "awaiting my review" queue (D-0113, 2026-11-27)

Owner's choice C (assistant suggested A). The workspace keeps one proposal sheet, adds a Reviews panel (author, each approver's latest verdict and reason, Approve / Request changes with a reason box) and turns commit into the author's Apply step, and adds an "awaiting my review" queue. The queue needs a proposal-list operation: a second scope expansion beyond R1, superseding spec #21's exclusion of proposal-list operations. Course basis for a filtered collection: CR-76 (Ch. 2 2.2 p4, 2.7 p16, TAUGHT). Draft demo flow, to confirm at the demo-plan stage: member drafts BUY 1 B and the analysis goes QUEUED to READY; the proposal appears in the approvers' queue; approver 1 requests changes and the member's Apply gets 409; approver 1 approves; approver 2's Apply gets 403; the member applies and sees the receipt.

### R5a. One filtered proposal collection behind the queue (D-0114, 2026-11-27)

Owner's choice A. One additive operation, `GET /groups/{g}/proposals`, with optional `awaiting=me` and `author=me`, returning `{"proposals": [...]}` summaries (terms, state, author, latest scenario status, review status). Any member may call it; outsiders get 404. `awaiting=me`: DRAFT, at least one READY scenario, the caller is an approver who is not the author, and the caller's latest review is not an approval. The service owns that rule (CP-02). Course basis CR-76 (TAUGHT). ADR-0007 updated.

## Review workflow: carried into the spec and demo plan

### Who may act, and when

| Action | Who | When | Otherwise |
| --- | --- | --- | --- |
| Draft a proposal | Any member; becomes its author | Any time | 401 / 404 as today |
| Request a scenario | Any member | Proposal is DRAFT | 409 as today (committed, infeasible) |
| List proposals (`awaiting=me`, `author=me`) | Any member | Any time | 404 outsider |
| Approve | An approver who is not the author | DRAFT with at least one READY scenario | 403 member or author; 409 `SCENARIO_NOT_READY` |
| Request changes (reason required) | An approver who is not the author | DRAFT with at least one READY scenario | Same as approve; 400 without a reason |
| Commit (Apply) | The author only | At least one approval, no outstanding change request, READY scenario at the current version (ADR-0006) | 403 non-author; 409 no approval / change requested / stale |
| Replay a commit key | The author, still a member | Any time after the first attempt | 403 anyone else |

Error codes and the review operation's path and body are spec-stage details (prep Q8 decides whether one of these additive changes is the CP-11 change).

### What each role sees in the workspace

| Role | Queue | Proposal sheet | Buttons that succeed |
| --- | --- | --- | --- |
| Author (member or approver) | "My proposals" with each proposal's review status | Terms, author, scenarios, Reviews panel with every approver's latest verdict and reason, Apply step with the reason it is locked | Request scenario; Apply once approved; replay |
| Approver who is not the author | "Awaiting my review" | Same sheet; Approve / Request changes with a reason box | Approve; request changes; request scenario |
| Member who is not the author | "My proposals" (their own) | Same sheet, read-only review panel | Request scenario on any DRAFT |
| Outsider / no token | Nothing | Errors only; protected data cleared | None |

All buttons stay clickable for every identity so the backend's real 403/409 shows (spec #21 F14 kept). Two tabs with different identities stand in for two people.

### Demo run sheet (decided at W3, D-0134; targets until rehearsal)

1. Slides (2 min): product and roles, architecture, hardest problem (verified claims only, D-0133).
2. Startup (30 s): prebuilt images, `docker compose up -d --wait`, `docker compose ps` all healthy.
3. Happy path (2 min): member drafts BUY; scenario request with provider `delay` so QUEUED → RUNNING → READY is visible; compare with `metricUnits` labels; one log grep across API, worker, provider by request id; replay the scenario request with the same key → same `scenarioId`, one `job.claimed`, one snapshot.
4. Review and apply (2 min): approver 1 under "Awaiting my review" requests changes; member Apply → 409; approver 1 approves; approver 2 Apply → 403 (named attack: broken object-level authorization); member applies; receipt.
5. Failure and compensation (2 min): `/_control` 503 ×2 → backoff retries → READY; then capture failing persistently (`operation: capture`) while the snapshot succeeds → capture intent, reconciling void `voided`, FAILED with the "Request new scenario" panel; portfolio read still works.
6. Race script (1 min).
7. `scripts/demo_crash.py` (1 min): kill the worker after the capture intent commits, restart, capture replays `captured`, READY with one usage charge. If unreliable in rehearsal: forged-token 401, with the crash script's recorded output kept.
8. Buffer (30 s). Fallback: a running environment and recordings.

### Effects on the baseline questions

- Q4 (transitions): proposal states stay DRAFT and COMMITTED; review status is derived from review records, not a new state.
- Q8 (contract change): the review operation, the list and the author field are additive; one of them could serve as the CP-11 change alongside CP-32.
- Q12 (other POST keys): decide whether the review POST takes an `Idempotency-Key`.
- DoD 1 and 4, `tests/race_harness.py` and the frontend browser tests need updating in the tickets.

## Baseline decisions

### Q1 (prep Q6). Same-repo Flask provider with header-triggered failures (D-0115, 2026-11-27)

Owner's choice A (assistant suggested B, provider-side failure mode). The mock price provider is a small Flask app in this repository, run as its own Compose service with its own port and fixture copy, and never called inside a database transaction (CR-49, TAUGHT). Demo failures are triggered by request headers, as `<Ref>/chapter9/payment_provider.py` L17-52 does with `X-Demo-Fail` and `X-Demo-Slow`. Because the worker is the caller, Q1a settles how those headers get onto the worker's requests.

### Q1 revisited. Failures armed through a provider control endpoint (D-0116, 2026-11-27)

Owner's choice A, after comparing the A3 grill's control-endpoint option. Supersedes the header part of D-0115; Q1a (how headers reach the provider) is withdrawn. Failures are armed on the provider with `POST /_control {mode, times, key?}` (modes: timeout, 503, misaligned dates). Without a key it arms the next N calls, which suits the live demo because the worker claims a job seconds after the 202; with a key it arms one job, which suits tests that control when the worker runs. State is in memory (the crash demo kills the worker, not the provider). The provider has no host port and sits on the internal Compose network; an optional control token from the environment is a spec detail. The API and worker carry no demo input (CP-14). EXT on CR-49: the course forwards `X-Demo-Fail` from its worker (`<Ref>/chapter9/worker.py` L19-23; `demo.py` L40-55).

### Q1b investigation: where a side-effecting foreign call fits (2026-11-27)

The owner asked whether a purchase at trade commit, or a card charge paying the stock-data provider, fits better than billing per price snapshot, noting that data is usually bought by subscription.

Evidence:
- Outline §2 (p1): the foreign step must be "made safe to retry, with compensation when a later step fails"; it lists "a maps or weather API" as acceptable services, so a read-only call is allowed. §6.2 (p4) and §7 (p5) accept "compensation, or a human step". p5 lists "a declined payment, a timeout, a retried request" as graceful failures. CR-55 records that a read-only lookup has nothing to compensate.
- Proposal p3 §6: the foreign service is a mock returning deterministic daily prices for scenario analysis; p4 §9: "no trading costs"; paper trades only.
- Real market-data pricing (public pages, 2026-11-27): [Marketstack](https://marketstack.com/pricing) sells monthly or yearly plans with a monthly request quota (Basic "10,000 Requests / mo") and per-request overage ("+ 0.003996 each"); [EODHD](https://eodhd.com/pricing?via=kmg) sells monthly plans with a daily call quota ("API calls / day"), weighted credits ("1 for EOD/live"), and an "extra-calls buffer". Both include historical end-of-day data. ClearFolio's 61 daily closes are historical end-of-day data, not real time. So a subscription with metered calls is the realistic model; a bare per-snapshot price is not.

| Rank | Option | Alignment with proposal and CP rows | Time | Makes sense as a workflow |
| --- | --- | --- | --- | --- |
| 1 | **Metered calls under a data plan.** Each snapshot request counts against the company's plan quota under its key, so a retry is never metered twice; an exhausted quota is a 402 decline (terminal, FAILED); a later failure (misaligned dates, result write) returns the usage with a credit-back by key, and a credit that keeps failing leaves a dead-letter record | High: one price provider as proposed; meets CP-07 with a real effect, CP-08 by compensation, the p5 decline demo | About one day (same as per-snapshot billing) | Good: matches quota and overage plans; "bad data gets credited" is the one stretch |
| 2 | **Read-only snapshots with a subscription API key** (key from the environment, CR-64; idempotency key only fixes the price window) | Medium: compensation stays the human step (CR-55), allowed by §6.2/§7 but not §2's wording; no decline demo | Least | Best: what a real client does |
| 3 | **The group buys a data plan by card.** New `POST /groups/{g}/data-plan` (202); the worker charges a payment sandbox (key `plan-{g}-{period}`), activates the plan at the data vendor, and refunds the charge if activation fails; scenarios fail without an active plan | Low: a new feature and a second mock service the proposal never mentions; the scenario worker is still needed for CP-25 to CP-29 | 1.5 to 2.5 days, plus UI and contract | Good and easy to explain (it is the course's charge/refund flow), but it is a billing product, not portfolio review |
| 4 | **A purchase at trade commit** (a broker or commission call) | Lowest: contradicts paper trading and "no trading costs" (p4); makes the 201 commit asynchronous or reversible, rewriting ADR-0003, DoD 1 and the race script | 2+ days | Natural in a real brokerage, wrong for a paper portfolio |

### Q1b. Metered provider calls under a data plan (D-0117, 2026-11-27)

Owner's choice 1 from the ranking above, with a caveat: the compensation case must be one that actually happens. The worker's price call is metered against the company's plan quota under a key derived from the scenario id, so a retried call is never metered twice (CR-52, EXT). An exhausted quota is a 402 decline: terminal, FAILED (CR-54). Usage is the company's cost, never the group's ledger (CP-29). Q1c settles the compensation case.

### Q1c investigation: compensation cases that really happen (2026-11-27)

- Providers usually do not bill failed calls: "You won't be charged for failed API calls" ([AssemblyAI](https://www.assemblyai.com/docs/faq/are-customers-charged-for-api-calls-that-result-in-errors)); "unsuccessful requests do not count against your credits" ([happi](https://docs.happi.dev/reference/unsuccessful-requests)). That is the provider's rule, not a compensation ClearFolio performs.
- Work already delivered stays billed: OpenRouter's insurance "does not cover charges for auxiliary services that already ran before the response failed" ([OpenRouter](https://openrouter.ai/docs/projects/docs/guides/features/zero-completion-insurance)). So a vendor crediting back delivered-but-unusable data is rare.
- Authorize, then capture or cancel, is everyday practice: "Authorizing a payment guarantees the amount by holding it"; "If you need to cancel an authorization, you can cancel the PaymentIntent"; "If the authorization expires before you capture the funds, the funds are released" ([Stripe holds](https://docs.stripe.com/payments/place-a-hold-on-a-payment-method)).
- Course fit: Ch. 9 is a hold that is confirmed or released (9.1 p1-2), compensation as a new forward action (9.4 pp6-7, CR-55) and expiry enforced by the rule rather than a sweep (9.5 p7, CR-58).

| Rank | Compensation case | Really happens? | Course fit | Cost |
| --- | --- | --- | --- | --- |
| 1 | **Authorize on fetch, capture on success, void when a later step fails.** The snapshot call places a usage hold and returns the data; READY captures it; misaligned dates, a proposal committed meanwhile, or retries exhausted after the fetch void it; the provider releases an uncaptured hold when it expires | Yes: card holds work exactly this way | Strong: Ch. 9 hold, confirm, release and expiry | Two more keyed calls (capture, void) and their failure handling |
| 2 | **Charge on fetch, credit back when a later step fails** (the previous form) | Rarely: delivered work stays billed | Medium: compensation, but a stretch in this domain | Same calls as 1 |
| 3 | **Provider does not bill failed calls** | Yes, commonly | Weak: no compensating action by ClearFolio; CP-08 falls back to the human step | Least |

### Q1c. Authorize on fetch, capture on READY, void when a later step fails (D-0118, 2026-11-27)

Owner's choice A from the ranking above. The snapshot call places a usage hold and returns the prices; READY captures it; missing or misaligned dates, a proposal committed meanwhile, or retries exhausted after the fetch void it; the provider releases an uncaptured hold on expiry. Capture and void are keyed (`capture-{id}`, `void-{id}`). Void is the CP-08 compensation. Q2 to Q5 must cover failures of capture and void. ADR-0008 (D-0119) records Q1 to Q1c. GLOSSARY: Price provider, Data plan, Usage hold.

Provider items carried to later questions: whether the API keeps its local fixture for the synchronous feasibility check (Q11); the provider stays out of the API's readiness (CR-66, TAUGHT; Q7).

### Q2 (prep Q1). One outbox table, lock held for one attempt, display-only RUNNING (D-0120, 2026-11-29)

Owner's choice A: the Assignment 3 outbox design (A3 ADR 0007, D-0013) with two adaptations. One `outbox` table with `kind` (`analyze`) and `UNIQUE(kind, scenario_id)`. The worker claims a pending row with `FOR UPDATE SKIP LOCKED` and holds that lock for **one attempt** (snapshot, then capture or void), writing the outcome and committing in the same transaction. On a temporary failure it records `attempts` and `next_attempt_at`, commits and releases the lock, as the course's `entry_bump` leaves a row pending; no lock is held through a backoff wait. Right after claiming, the worker commits `RUNNING` on the scenario in a separate short statement, for display only (CP-26, CP-33); correctness rests on the outbox lock. A crash rolls the attempt back to pending; the scenario reads RUNNING until a worker reclaims the row. Capture or void that keeps failing becomes a dead-letter record on the outbox row. Only the outbox row is locked during provider calls. Correction recorded: holding the lock is not in real tension with ADR-0006, since the worker computes from inputs stored on the job and holds no portfolio snapshot. Rejected: B (lease, calls outside a transaction), C (scenario row as the queue). ADR to follow after Q2 crash recovery, Q4 and Q5.

### Q3 (prep Q2). Recovering a stuck or reclaimed job (D-0121, 2026-11-29)

Owner's choice A. The worker's session sets `idle_in_transaction_session_timeout` above the provider HTTP timeout times three calls (for example 2 s and 10 s), so a hung worker's session ends, its lock is released and the attempt rolls back. An expired usage hold found on reclaim is terminal: nothing to void, scenario FAILED with `HOLD_EXPIRED`, member requests a fresh scenario (one key per scenario stays intact for CP-07). On SIGTERM the worker abandons the attempt. The restart script shows a kill mid-attempt ending in READY. Labels: ENG (PostgreSQL docs) for the timeout; EXT on CR-50, CR-58 for the expiry rule. Rejected: re-hold under a fresh key; HTTP timeout only.

### Q4 (prep Q4). Scenario transitions; RUNNING between retries (D-0122, 2026-11-29)

Owner's choice A. QUEUED → RUNNING on claim; RUNNING → READY when the result commits and the hold is captured; RUNNING → FAILED on a terminal error (402 decline, misaligned dates, `HOLD_EXPIRED`, proposal committed meanwhile, retries exhausted), voiding any hold. READY and FAILED are final; a FAILED scenario is never retried in place. Between retries and after a crash the scenario stays RUNNING (only `attempts` and `next_attempt_at` change). The worker checks for a committed proposal before calling the provider, so that case takes no hold. `portfolioVersion` is the request-time version; ADR-0006's commit check is unchanged. Commit on QUEUED, RUNNING or FAILED returns the existing 409 `SCENARIO_NOT_READY`; the contract's "This version only produces READY" (L440) is rewritten. ENG (CR-51, gap CR-72).

### Q5 (prep Q11). Feasibility stays synchronous on the API's fixture (D-0123, 2026-11-29)

Owner's choice A. The scenario request still checks feasibility at the API's local fixture valuation price and returns 409 before 202 (code today: `clearfolio/services/proposals.py` L55-66); it stores cash, holdings, portfolio version and the expected valuation date on the job. The worker computes only from those inputs plus the provider's prices; any disagreement fails the scenario and voids the hold. Commit is unchanged (L176-183: re-check and record at the local fixture price). The API never calls the provider in a request path (CP-29). Defense line: the API decides feasibility and applies the trade from its own data; the provider supplies history for analysis. Rejected: commit at the scenario's saved price; feasibility in the worker (breaks published 409s, CR-06).

### Q6 (prep Q3). Strict date alignment against the job's stored window (D-0124, 2026-11-29)

Owner's choice A. The request stores `dateRange`, `fixtureVersion` and `observationCount` on the job beside the valuation date; QUEUED and FAILED scenarios report these request-time values, so the Scenario schema's required fields (contract L553-566) stay required: the prep finding is solved without a breaking change (CR-06). Aligned = every security in both holdings has exactly the stored 61 dates, strictly increasing, no duplicates, last date = valuation date. The provider adapter checks shape; a pure domain function `validate_aligned` checks alignment before `risk.calculate_risk` (INTERP CR-09, CR-63). Misalignment is terminal: FAILED `MISALIGNED_DATES`, hold voided, no retry (CP-27; INTERP CR-54). Gap CR-73; authority proposal p3 section 6 and `docs/risk-fixture-oracle.md`. Rejected: intersection with a floor; retry once; loosen the schema.

### Q7 (prep Q5). Retry and compensation budgets with capture reconciliation (D-0125, 2026-11-29)

Owner's choice: revised A, refined twice by the owner (five concerns, then three clarifications), all accepted.

- **Processing budget:** 3 *committed* attempts per job, shared by snapshot and capture. Base 0.5 s, factor 2, full jitter, cap 4 s, 2 s per-call timeout; all from the environment (CR-64).
- **Classification:** retried = timeout, refused connection, 500/502/503/504. Terminal at once = 402, other 4xx, malformed body, misaligned dates.
- **Capture intent:** before sending capture, the worker commits `capture_requested_at` and the computed result on the scenario's job record in a separate short statement (same mechanism as the D-0120 RUNNING commit; the outbox row stays locked). If that write fails, capture is not sent. A reclaimed job that has an intent skips straight to reconciliation and only ever publishes the stored result, so READY is never built from a rolled-back calculation. (Recomputing from stored inputs plus the replayed snapshot is deterministic, but storing the result removes the dependence on the provider.)
- **Compensation budget:** 3 further committed attempts, only for the reconciling void. Void names the hold by the snapshot key (`scenario-{id}`) and returns its final state: `captured` → READY from the stored result; `voided`, `expired` or `none` → FAILED (`PROVIDER_UNAVAILABLE` or the terminal reason).
- **Dead letters:** void budget exhausted → scenario FAILED (member never waits on cleanup) and the outbox row dead-lettered as `CAPTURE_UNRESOLVED` (intent committed; ClearFolio may have been charged; ERROR; a person reconciles with the provider's record) or `VOID_UNRESOLVED` (no intent; cannot have been charged; plan quota reserved until expiry).
- **Provider atomicity:** capture, void and expiry are mutually exclusive transitions of one hold, serialized in the provider's store. Capture first → void returns `captured`. Void first or expired → capture rejected. A timed-out capture still in flight and a concurrent void cannot both win.
- **Documented limits:** crashed or timed-out-session attempts roll back their increment and do not count; hold expiry ends crash loops only for uncaptured holds (after capture, a crash loop at the READY commit is our own bug); 30 s is an expected demo time, not a deadline.

Course fit: compensation as a forward action (CR-55), keyed replays (CR-52), dead letter (CR-56), expiry by rule (CR-58), hold lifecycle (Ch. 9 9.1 pp1-2). EXT on CR-70, CR-54; ENG numbers. No new endpoint or table.

### Q8 (prep Q9). CP-17 is the timeout with bounded retry and backoff (D-0126, 2026-11-29)

Owner's choice A. CP-17 is met by the provider-call timeout with bounded, jittered exponential retry and backoff from D-0125; no extra mechanism. Defense framing: CP-17 is the mechanism; CP-28 is what the member sees when it is exhausted. A circuit breaker (CR-69) is named in the report as the next step. EXT on CR-70; REQ wording outline section 2. Rejected: breaker, per-member rate limit.

### Q9 (prep Q7). Worker health by heartbeat file (D-0127, 2026-11-29)

Owner's choice B: each loop iteration touches a heartbeat file; the Compose healthcheck fails when it is older than about 15 s. A database outage stops the loop and turns the worker unhealthy; a provider outage never does (CR-66, INTERP). No HTTP server in a worker that serves no requests; queue monitoring is a future addition for a different problem. Assumption checked: CP-15 says only "Liveness and readiness health checks" (outline sections 2, 4, 7), so separate worker endpoints are not required; the report states CP-15 is met by the API and extended to the worker. Gap CR-74; ENG. Carried to wrap-up: the CP-15 row also lists the provider as remaining; since it is already a Flask app, a one-route health check for its Compose healthcheck is the obvious minimal answer (to confirm).

### Q10 (prep Q10). Request id on the outbox row, carried to the provider (D-0128, 2026-11-29)

Owner's choice A. The API stores the request id on the outbox row; the worker restores it into its logging context per attempt and logs `requestId`, `scenarioId` and `attempt` on every line, and sends `X-Request-ID` to the provider, which logs it. Events: `job.claimed`, `provider.call` (operation, status, `durationMs`), `job.ready`, `job.failed` (reason), `job.dead_letter` (reason, ERROR). No subject, token or header values in any log, as in the milestone request log; a test checks worker and provider logs (CR-31). INTERP on CR-61; ENG on CR-60, CR-62. Rejected: per-attempt id; scenario id only.

### Q11 (prep Q8). Consumer-driven contract extension (D-0129, 2026-11-29)

Owner's choice D′ with the owner's refinements; the owner set the goal: additions with a real consumer rather than proposal-driven redundancy.

- **Primary CP-11 change: optional `failure` on FAILED scenarios** `{code, message, recommendedAction}`, demonstrated in the CP-28 failure demo.

| Consumer code | Internal causes | recommendedAction | Frontend |
| --- | --- | --- | --- |
| `PROVIDER_UNAVAILABLE` | retries exhausted, hold expired | `REQUEST_NEW_SCENARIO` | message + "Request new scenario" (normal feasibility and authorization checks) |
| `PRICES_TEMPORARILY_UNAVAILABLE` | 402 plan exhausted | `REQUEST_LATER` | "try again later"; no waiting period promised (may need admin action) |
| `PRICE_DATA_INVALID` | misaligned or malformed data | `NONE` | message, no retry action |
| `PROPOSAL_ALREADY_COMMITTED` | proposal committed meanwhile | `NONE` | message |

- Internal reasons (`HOLD_EXPIRED`, `MISALIGNED_DATES`, 402, dead letters) stay in logs and on the outbox row.
- `code` and `recommendedAction` are **strings with documented known values**, not closed enums; unknown value → show `message`, no action.
- **FAILED is terminal by status alone**: the frontend stops polling on `status`, and uses `failure` only for what to show (fixes `frontend/workspace.js` L722-724, which treats any non-READY result as pending).
- **CP-32: optional structured `metricUnits`** on `PortfolioView` (`{unit, period}` per metric). It describes what a value represents; the frontend derives labels (today hardcoded, L997) and selects its existing formatters (L732-733), falling back to today's strings. No formatting engine.
- **Order:** terminal FAILED and polling → failure codes and actions → metricUnits and fallback → derived labels → derived formatting. **Fallback if time is short: E′** (derived formatting deferred).
- **Compatibility evidence, corrected:** the assistant earlier said the milestone conformance suite would run unchanged; it cannot, since `tests/conformance.py` L120-122 asserts "First scenario poll must be READY". The suite is relaxed to poll until terminal. The contract always listed all four statuses and a `statusUrl`, so a contract-following client is unaffected, but the async lifecycle is a behavioural change and is documented separately (CR-32). Likewise `Error.code` is a closed enum (contract L733-735): ADR-0007's new codes and the non-author 403 are qualified the same way in the compatibility notes.

TAUGHT additive change (CR-06); REQ CP-11, CP-32; ENG shapes.

### Q12 (prep Q12). Idempotency keys on scenarios, drafts and reviews (D-0130, 2026-11-29)

Owner's choice C′. Optional `Idempotency-Key` on `POST …/scenarios`, `POST …/proposals` and the review POST, beside commit's required key, all through one shared keyed-command helper extracted from `_commit_once` (`clearfolio/services/proposals.py` L120-150). `idempotency_outcomes` (already generic, migration 002 L27-39) gains `subject` in the final-phase migration: a key replays only for the member who bound it (same rule as ADR-0007's commit replay). `save_outcome` takes the status (202 for scenarios; today hard-coded 201/409, `clearfolio/db/proposals.py` L87-91). Headers optional so milestone clients keep working; the workspace sends keys. **No planned fallback**: if time runs short, missing coverage is an implementation gap, not a weaker design (owner).

Why: outline section 2 (p1) "State-changing operations that a client may safely retry (idempotency keys)" has no cost exception. Scenario requests now bill the data plan; duplicate drafts load review queues; a delayed review retry can overturn a later change request (owner's point; the assistant's "reviews are naturally idempotent" is withdrawn). TAUGHT CR-04, CR-10 (Ch. 3 3.3 p3); EXT subject binding. ADR to write at wrap-up with the outbox ADR.

### Q13 (prep Q13). Worker authenticates with an account API key (D-0131, 2026-11-29)

Owner's choice A. The worker sends `X-Api-Key` (static account key from the Compose environment, never in code); the provider returns 401 without it; one key = one data plan. The control endpoint takes a separate optional token (D-0116). The job stores the requesting member's subject for audit; the provider never receives it; the worker never sees or logs the member's bearer token. Vendors identify the paying account by API key (Q1b pricing pages). TAUGHT CR-64; INTERP CR-31. Rejected: no credential; worker service token.

### W1. Provider health by one `GET /health` route (D-0132, 2026-11-29)

Owner's choice A: `GET /health`, 200, no auth; the Compose healthcheck curls it; the worker `depends_on: condition: service_healthy`; the provider stays out of the API's readiness (CR-66). Assumptions checked: CP-15 (outline section 2 p2, "liveness/readiness health checks") does not require separate endpoints per process; the provider has no external dependency today. Caveat for the spec: if the provider gets a durable hold store, `/health` checks it. ENG; INTERP CR-66.

### W2. Three slides; hardest problem = paying only for usable data across crashes (D-0133, 2026-11-29)

Owner's choice A, refined. Product (users and review roles); architecture (layers, job + outbox in one transaction, worker → adapter → mock provider, usage-hold lifecycle, request-id path); hardest problem (one-attempt lock, capture intent before capture, reconciling void, two dead-letter cases). **The hardest-problem slide claims only what is implemented and verified**, each claim tied to the demo step or test that shows it; accepted but unverified parts are labelled design or limitations. The shared-cash concurrency guarantee stays as the live race-script step. Supersedes the milestone "No slides" line (`_internal/docs/stage-plan.md` L71) for the final demo. Outline section 6.3 p5; CP-23, CR-47.

### W3. Evidence-driven demo run sheet (D-0134, 2026-11-29)

Owner's choice D′, refined from the owner's option D (see the run sheet above). The owner's corrections: always-503 on the snapshot places no hold, so compensation is shown by a persistent capture failure; scenario replay (Q12) is shown, not only commit replay; RUNNING needs a controlled delay; startup uses prebuilt images. `/_control` gains `delay` and `operation` (extends D-0116, no new endpoint). Named attack for CP-04 and CP-22f: broken object-level authorization. Outline section 6.3 p5 needs one security measure, so the 403 suffices and the time goes to live evidence for the hardest-problem slide.

### ADRs and glossary (D-0135, 2026-11-29)

ADR-0009 (outbox, worker, retries, capture reconciliation) and ADR-0010 (keys on every POST) written; ADR-0008 updated for `operation` and `delay`. GLOSSARY: Idempotency key widened; Outbox, Dead letter, Scenario failure added.

## Review amendments (owner's pre-spec review, 2026-11-29)

### B1. Capture intent on the scenario row; reclaim resumes capture (D-0136)

Amends D-0125 and D-0134. `scenarios.capture_intent` (JSONB: stored result and timestamp; the API never reads it) is written by the worker's second connection in a short transaction that commits before capture is sent. The attempt transaction never writes the scenario row before its final write, so nothing blocks behind the outbox lock; `results` cannot hold the result early (`CHECK ((status = 'READY') = (results IS NOT NULL))`, migration 002).

- **Immutable intent:** written only `WHERE capture_intent IS NULL AND status = 'RUNNING'`; recovery reuses it, never overwrites it.
- **Reclaim routing by committed state:** terminal scenario → close the outbox row, no normal processing; intent with processing attempts left → resume capture under `capture-{id}`; processing budget exhausted → resume compensation. Restarts never reset a budget.
- **Stale workers:** every scenario write is conditional (`status = 'RUNNING'`; `capture_intent IS NULL` for the intent); a worker whose attempt transaction was terminated abandons processing when it detects the dead connection; provider atomicity and keys cover requests already in flight. The stored result is deterministic from stored inputs and the keyed snapshot, so no claim token is needed.
- **Visibility:** worker connections stay at READ COMMITTED.

| Crash point | On reclaim | Result |
| --- | --- | --- |
| Intent committed, capture never reached the provider | capture sent for the first time | READY, one charge (FAILED, zero, if the hold expired) |
| Provider captured, local READY lost | capture replays `captured` | READY from the stored result, one charge |
| Provider unreachable through both budgets | void unconfirmed | FAILED, `CAPTURE_UNRESOLVED` |

**Crash demo:** the provider's `delay` applies after it commits its effect and before it responds. `demo_crash.py` uses the after-capture point with longer call and session timeouts from the environment, and asserts: before the kill, the provider shows the capture and the scenario is not READY; after restart, READY with the stored result, exactly one charge, outbox entry completed. Limitation: with in-memory provider state this proves worker crash recovery, not a simultaneous provider crash.

### B2. Proposal-row lock for proposal state, portfolio lock for cash (D-0137)

Owner's choice B (the assistant suggested reusing the portfolio lock; the owner weighed ClearFolio's multi-user evolution higher: lock the smallest resource that protects each invariant).

- **Apply:** portfolio row `FOR UPDATE` → proposal row `FOR UPDATE` (fixed order) → recheck. **Review:** proposal row `FOR UPDATE` only → recheck. Change request first → apply 409; apply first → review 409 `PROPOSAL_ALREADY_COMMITTED`.
- **In-flight analysis:** the intent transaction takes the proposal row `FOR SHARE` (waits for a commit in progress), then reads state. COMMITTED → no intent, void, FAILED `PROPOSAL_ALREADY_COMMITTED`, zero charges. DRAFT → intent committed; from then on capture wins and READY is published with one charge even if a commit lands later. The pre-fetch check is only a saving.
- No path takes the proposal lock before the portfolio lock, so no deadlock. D-0109 unchanged. Reviews of different proposals run in parallel.
- TAUGHT row locks (CR-17, Ch. 7 7.1.3-7.1.4 pp6-11); ENG/EXT ordering and share-lock check; extends ADR-0003.

### B3. Data-preserving migration with ownership restrictions (D-0138)

Owner's choice A with four refinements. Nullable `proposals.author_subject` and `idempotency_outcomes.subject`; milestone rows stay NULL.

- Committed proposals and ledger rows unchanged and readable; `author: null` documented as unknown (created before reviews).
- Legacy drafts readable; scenario request, review or apply → 409 `PROPOSAL_AUTHOR_UNKNOWN` ("draft a new proposal"); never in `awaiting=me`.
- Legacy stored outcome replay → 409 `IDEMPOTENCY_KEY_REUSED` (same as another member's key); the refusal neither overwrites the outcome nor re-executes. Documented compatibility limitation.
- **New records always carry a subject:** application and acceptance tests, plus a migration-set `legacy` flag with `CHECK (legacy OR subject IS NOT NULL)` (assistant's enforcement suggestion).
- **Frontend:** legacy drafts marked ("Legacy draft · Author: Unknown · created before ownership tracking; cannot be analysed, reviewed or applied") with "Create new draft from this proposal" reusing the draft endpoint (caller becomes author). No ownership claiming.
- **Acceptance case:** a populated milestone database migrated to the new schema.
- Described as a data-preserving migration with intentional behavioural restrictions. TAUGHT expand-phase nullable column (CR-29).

### Non-blocking and deferred findings (D-0139)

Recorded as the owner wrote them, for the spec, tickets, rehearsal and report:

- **Compatibility, qualified:** document the change from approver-only commit and replay and the new codes in closed enums; demonstrate narrowly with an old consumer reading optional `failure`/`metricUnits` and a new consumer handling their absence (the polling test alone does not demonstrate it).
- **Provider restart and human recovery:** the spec states which provider records survive restart and what the worker-only crash demo proves; for `CAPTURE_UNRESOLVED`, who checks the provider record, by which key (`scenario-{id}`), and how the resolution is recorded; a fresh scenario can incur a second charge meanwhile.
- **Reproducible validation inputs:** store the immutable fixture version or the exact expected dates and the API's valuation price; tests for a wrong interior date (right count and end date) and a different valuation price on matching dates.
- **Provider controls protected:** `/_control` enabled only by an environment flag, then requires its own credential; the data-plan key confers no control permission.
- **Spec and tickets:** contract before handlers; per keyed POST pin key scope, changed-body reuse, simultaneous duplicates, authorization before a stored response, and a delayed replay of an earlier approval after a change request (original outcome, approval not reinstated).
- **Implementation evidence:** carry forward milestone evidence; for concurrency show distinct valid commands with distinct keys competing for the same cash, the final balance and ledger, the reproduced race and why the lock prevents it.
- **Rehearsal and defense:** fresh drafts for failure and crash steps; rehearse the corrected crash point and one small live change with a focused verification command; protect defense time (crash recording fallback).
- **Report and freeze:** space for three to five real AI examples (candidates: the D-0129 conformance claim, the D-0130 review replay); verify report sections, README, OpenAPI, `.gitignore`, incremental history, grader access, Moodle URL and the exact `final` tag.

ADR-0009 and ADR-0007 updated for B1 to B3.

## Spec review resolutions (D-0141)

- Persist the move into compensation and the first failure reason before the first void. A reclaim at that point resumes void only with the saved budget. An exhausted void without intent keeps the original member-facing action. Unresolved capture shows a support message without a retry action.
- The owner confirmed that a current member presenting the original legacy Apply key on its visible legacy target gets a generic key-reuse refusal without revealing its stored response. Fresh commands on a legacy draft return the unknown-author conflict. For owned proposals, current authority comes before saved response replay. Replay comes before mutable business checks. A blocking review takes precedence over stale analysis on fresh Apply.
- The owner confirmed a credentialed, read-only lookup of the live hold and keyed capture result. Use it for crash proof and record manual findings on the PostgreSQL dead letter. If the provider lost its evidence, record unknown, keep follow-up open and preserve FAILED. A separate scenario can incur a second charge.

## Open questions

None in the final spec. Use issue #31 and the updated ADRs for ticket planning.

## Seed feasibility check (2026-12-03)

**Recommendation. Go for all seven states, with provider fault controls enabled for the demo stack.** The demo provider currently omits both control settings, so `/_control` returns 404. Enable it only in the demo Compose file with a dedicated key and keep the endpoint on the private Compose network. The ordinary stack defaults to controls off (`compose.demo.yaml:26–36`, `.env.example:25–43`, `price_provider/app.py:14–41,79–85`). Pause the demo worker while admitting each fault scenario and arming controls for its scenario-specific keys, then resume it. Reuse the container-local control request from `ComposeProof.provider` (`scripts/run_worker_recovery.py:153–178`).

- **FAILED. Go.** Arm one malformed snapshot and let the first void succeed. Expect `FAILED` with `PRICE_DATA_INVALID`, a `done` outbox row, and no change to assets or ledger. `run_compensation` provides this failure path with extra crash and retry steps. The simpler flow is covered by `test_real_provider_reconciliation_and_no_asset_effects`. The `snapshot_503` cue recovers to READY after one 503 (`scripts/run_worker_recovery.py:273–311`, `tests/test_compensation.py:42–73`, `_internal/final/demo/demo_cues.py:40–66`).
- **Dead letter. Go.** Let the snapshot succeed, then arm three keyed capture 503s and three keyed void 503s. Expect `FAILED`, outbox `dead` with `CAPTURE_UNRESOLVED`, and **Needs review** in the operator view. `test_dead_letter_retains_reason_and_counts_and_emits_error` gives the recipe. `run_capture` and `run_compensation` demonstrate recovery in isolated projects (`tests/test_compensation.py:76–94`, `scripts/run_worker_recovery.py:245–311`, `_internal/operator_browser/repository.py:15–22`, `_internal/operator_browser/static/operator.js:75–78`).
- **Time budget to `dead`.** One snapshot, three captures and three voids at up to 2 s each, plus up to 3 s of jittered backoff (0.5 + 1 s in each phase) and up to 0.6 s of idle polls. Budget about **17.6 s** on an otherwise idle, healthy stack, plus database and scheduling overhead. The injected 503s return immediately, so the configured backoff and poll budget for the seed path is **3.6 s** (`clearfolio/worker.py:26–58`, `clearfolio/services/analysis.py:14–28,61–122`, `price_provider/service.py:72–94`).

**Group 1.** Commit **BUY 1 C** first from CAD100 and A×1 at v0. The receipt and post-seed baseline are **CAD90, A×1 and C×1, v1, one ledger entry**. Create the remaining states against v1.

| State | Proposed terms |
| --- | --- |
| Unreviewed draft | BUY 1 C, with no analysis or review |
| Changes requested, revision 2 | Analyze BUY 2 C, request changes, then revise to BUY 3 C |
| Approved and ready to apply | SELL 1 C, with READY analysis for v1 and approval from the other Writer |
| READY analysis | BUY 4 C |
| FAILED analysis | BUY 5 C |
| Dead-letter analysis | BUY 6 C |

The live walkthrough starts with **BUY 1 C** (proposed CAD80, A×1 and C×2), then still revises to **SELL 1 A**. After the author applies the revised proposal, expect **CAD190, C×1, v2 and two ledger entries**. Its saved comparison uses v1. The old BUY 1 B costs CAD100, and selling A in the seed would consume the only A needed for the live revision. A later portfolio commit makes the separately seeded approval's v1 analysis stale (`clearfolio/db/seed.py:63–67`, `clearfolio/services/proposals.py:257–266,307–343,394–404`, `_internal/learning/final-demo.md:96–132`).

## Demo improvements decisions (2026-12-03)

| Grill decision | Accepted design | Record |
| --- | --- | --- |
| Q1, Q5 | Prioritize demo readiness for December 3, then finish the shipped documentation by the 11:55 PM deadline. | D-0207, D-0208 |
| Q3 | Classify 2xx API and provider health probes at DEBUG. Failed probes, unmatched routes and other requests retain INFO. `CLEARFOLIO_LOG_LEVEL` defaults to INFO in both Compose stacks. | D-0205, amends D-0025 |
| Q6–Q8, Q14 | Seed all seven states in Group 1 after a fresh run of the port-8387 demo stack. The owner approved the feasibility result, quantities and walkthrough above. Use the API, worker and scoped provider controls for state changes. Guard against a non-fresh database before writing. The grader, DoD and curl demo keep their existing fixtures and entry points. | D-0206 |
| Q2, Q4, Q9 | The presenter-only runner opens with every link. Terminal steps run and show live evidence, with a statement of what each demonstrates. Browser cues leave draft, analyze, review, revise and apply to the two live profiles. A failed step offers retry or skip. | D-0207 |
| Q11, Q13 | Rehearse the README startup from an extracted archive on port 8000 and run the ten DoD checks. Add quick-start links and align the README, shipped demo guide, logging design docs, presenter guide and editions, and CP status evidence. Retain the existing Compose command and four services. | D-0208 |
| Q10, Q12, Q15, Q16 | Use the completed grill, feasibility check, spec and four tickets on `main` in the main checkout. Run logging, seed, runner, then grader and docs. The operator-browser commit is an owner preflight item for implementation. | D-0205–D-0208 |

### Approved test seams and published spec

The owner approved these seams at Checkpoint 2. Publication is recorded in D-0209. [Spec #53](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/53)

| Slice | Approved verification |
| --- | --- |
| Logging | Use the existing request-log capture fixture at the HTTP seam. Check default INFO, DEBUG opt-in, failed readiness, unmatched routes and normal requests. Verify Compose propagation of the log-level setting. |
| Seed | Run from a fresh demo stack and verify all seven states through public reads and the operator view. Check the non-fresh rejection, the approved draft's v1 applicability, and the unchanged ledger on failure. |
| Runner | Unit-test the step catalogue, then run the non-interactive `--auto` dry run on the seeded stack. Rehearse the keypresses and live browser cues with the two profiles. |
| Grader and docs | Rehearse the README from the built and extracted zip through all ten DoD checks. Run the submission-package tests for the export boundary and shipped links. |

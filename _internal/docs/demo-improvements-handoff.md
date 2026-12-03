# Codex handoff: demo runner, seeded demo states, quieter health logs, grader startup

## Resume here

The feasibility check, design record, spec and ticket publication are complete. The approved seed quantities and test seams are in [the final design record](../final/final-design.md). Journal D-0205 through D-0210 records the decisions and publication. Resume with Phase E and use the current issue bodies as the source for acceptance criteria.

| Order | Ticket | Native blockers to verify | State at handoff |
| --- | --- | --- | --- |
| 1 | [#54 Quiet successful health probes](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/54) | None | Open, `ready-for-agent` |
| 2 | [#55 Seed Group 1 demo states](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/55) | None | Open, `ready-for-agent` |
| 3 | [#56 Press-space terminal demo runner](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/56) | #55 | Open, unlabeled |
| 4 | [#57 Grader startup and docs](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/57) | #54, #55, #56 | Open, unlabeled |

The parent is [#53](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/53). The GitHub CLI now reads the repository and `git ls-remote` confirms remote `main` at `cf8680bc47d4106d7c7593c5955698c3cf548818`, matching the local HEAD at this handoff. GitHub currently shows zero native sub-issues on #53 and zero native blockers on #56 and #57. The issue bodies already record the intended relationships.

1. From the project checkout, recheck the issue state and add any missing native links with `gh`. Apply `ready-for-agent` to #56 and #57 only after reading back all four blocker edges. Keep #53 unlabeled. The example below applies to the observed empty relationship state.

   ```sh
   gh issue edit 53 --add-sub-issue 54,55,56,57
   gh issue edit 56 --add-blocked-by 55
   gh issue edit 57 --add-blocked-by 54,55,56
   gh api 'repos/{owner}/{repo}/issues/53/sub_issues' --jq 'map(.number)'
   gh issue view 56 --json blockedBy --jq '.blockedBy.nodes[].number'
   gh issue view 57 --json blockedBy --jq '.blockedBy.nodes[].number'
   ```

   Verify children 54–57 on #53, blocker 55 on #56, and blockers 54, 55 and 56 on #57. Then run `gh issue edit 56 57 --add-label ready-for-agent`.

2. Complete the owner preflight below. The operator browser and its test are untracked at this handoff. `.gitattributes`, the journal and final design also have local changes. Include the handoff and Sol runbook updates in the preparation work so the next session starts clean. The session that claims a ticket needs permission to write `.git` and push to `main`.
3. Claim #54 when the preflight passes. Follow Phase E for one ticket, then report the tests, commit, GitHub state and remaining work. Continue in issue order after each report.

## Context

The December 3 plan prioritizes demo tooling for the demo, then the remaining documentation by the **11:55 PM** zip deadline.

1. **Quieter health logs.** Successful health probes go to DEBUG. Failed probes and normal requests stay at INFO.
2. **Press-space terminal demo runner.** One key moves to the next step. Each step shows what it demonstrates and why, renders the evidence, and links to where it lives. The runner opens with a welcome screen that lists every link.
3. **Seeded demo states.** Setup produces proposals in the states that are possible, so evidence is ready before the demo starts.
4. **Easy grader startup,** plus documentation aligned with the new state.

Codex follows `docs/agents/codex-fallback.md` after the owner says "use Codex". Phases A–D below preserve the preparation plan. The active work starts with the resume checklist above and Phase E.

## Decisions settled in the grill (2026-12-03; do not reopen)

| # | Decision |
|---|---|
| Q1/Q5 | Everything lands before tonight's zip. The demo comes first, later today: demo tooling must work before then; docs follow, still before 11:55 PM. |
| Q2 | The runner is for the presenter only. It lives under `_internal/` (export-ignored) and is not in the zip. |
| Q3 | Successful probes log at **DEBUG**. A log-level env var (e.g. `CLEARFOLIO_LOG_LEVEL`, default INFO) can make them visible. |
| Q4/Q9 | The runner is **hybrid**. The live workflow (draft → analyze → review → revise → apply) stays in the two browser profiles. The runner does every terminal step and shows a cue plus a clickable link for each browser step. Evidence renders in the terminal, with links. |
| Q6/Q14 | States are seeded **only on the demo stack** (`scripts/demo.py`, port 8387), **in group 1**. The grader stack, DoD checks and `demo_curl.sh` stay untouched. The cue sheet is re-baselined to the portfolio numbers after seeding. |
| Q7 | Seeded states come from **real API, worker and provider-control flows**, never SQL inserts. |
| Q8 | States to seed: unreviewed draft; changes-requested draft with revision 2; approved draft not yet applied; READY analysis; FAILED analysis (no ledger change); committed proposal with receipt; dead-letter outbox row visible in the operator view. |
| Q10 | **Compressed process.** This grill stands in for the design interview. Then feasibility investigation → spec issue → 4 tickets → ticket runs. |
| Q11 | Grader check: rehearse from the built zip, follow the README word for word, fix the docs, add a quick-start links block. No new startup wrapper. |
| Q12 | The owner commits the operator browser before handoff. |
| Q13 | Doc scope: presenter guide, shipped demo doc and README, logging design docs, **and** a refresh of the CP status table. |
| Q15 | Ticket order: logging → seed → runner → grader and docs. |
| Q16 | Codex works in the **main checkout**, as tickets #32–#52 did. |

## Step 0: owner, before handoff

1. Commit the operator browser work: `_internal/operator_browser/`, `tests/test_operator_browser.py`, the `.gitattributes` line, and journal D-0204/I-0160. Save this plan as `_internal/docs/demo-improvements-handoff.md` in the same commit, so Codex reads it from the repo.
2. Check that no Claude driver or scheduled resume is running (codex-fallback §1). Confirm that `git status --porcelain` prints nothing and that `python3 -m pytest` passes.
3. Launch Codex in the main checkout with network access and the Sol model selection below. Verify issue and Git access in the session that will claim #54.
4. Say "use Codex" and paste the prompt at the bottom.

## Matt skill to Codex step map

Codex has no skill bridge (stage plan §3). For each skill, use the codex-fallback equivalent below. Where a skill has no runbook, read `~/.agents/skills/<name>/SKILL.md` if it exists and follow its method.

| Skill | Where it applies | Codex equivalent |
|---|---|---|
| `grilling` / `/grill-with-docs` | Already done (the table above) | Phase B: record the decisions |
| `research` | Phase A seed check only | A one-page facts note (see Phase A) |
| `prototype` | Not used | The payoff is too low for the token cost (see Phase A) |
| `codebase-design` | Phase C seams | One `Step` shape (title, why, action, evidence, link, browser-cue flag) behind a small runner loop |
| `wizard` | Browser-cue steps | Borrow its "human-only step → wait for key" pattern for the cue screens |
| `/to-spec` | Phase C | codex-fallback §5 Spec |
| `/to-tickets` | Phase D | codex-fallback §5 Tickets |
| `/implement` + `tdd` | Phase E | codex-fallback §2 |
| `code-review` | Phase E | Two read-only `codex exec review` runs (Standards, then Spec) |
| `/handoff` | — | This file. The durable records are `final-design.md` and the journal. |

## Phase A: feasibility check, scoped to what can change the tickets

### How much feasibility work pays off

Every token spent on feasibility comes out of the same 5-hour window that must also cover four ticket runs. Each ticket run is already expensive: full suite of about 1,071 tests, two review runs, class alignment and journal entries. A feasibility check pays off only when its answer can change a ticket's scope or acceptance criteria **and** that answer cannot be found more cheaply inside the ticket's own test-first loop.

| Topic | Already known from this session | Could the answer change a ticket? | Cheaper inside the ticket? | Check now? |
|---|---|---|---|---|
| Logging | Hook, level argument, routes, two breaking tests and the docs list are all mapped (below) | No | Yes: the failing tests show it | **No** |
| Runner | Stdlib `termios`/ANSI is routine; the step order exists in `final-demo.md` | No: the hybrid scope is settled | Yes | **No** (drop the prototype) |
| Grader startup | Startup path, stale lines and test constraints are mapped (below) | No: the rehearsal *is* ticket 4's work | Yes | **No** (rehearse once, in ticket 4) |
| Docs inventory | Passage list is mapped (below) | No | Yes | **No** |
| Seeded states: FAILED and dead-letter | Unknown: whether provider control is on in the demo stack, and how long retries and backoff take to reach `dead` | **Yes**: could cut a state or change how it is produced | No: finding out mid-ticket wastes a whole run | **Yes, narrowly** |
| Seeded states: quantities in group 1 | Group 1 starts at CAD100, A×1; prices A=100, B=100, C=10 | **Yes**: the seeded commit must leave the live workflow runnable | Partly | **Yes, by arithmetic only** |

The first draft of this phase rebuilt containers, ran a prototype and wrote ranked options for five topics. That would cost about as much as one ticket run, for one topic's worth of decisions. The check below keeps only that one topic.

### A-check (Codex, read-only, no Docker, no tests, no prototype; cap about 15 tool calls)

1. **FAILED and dead-letter reachability.**
   - Read `compose.demo.yaml` and `.env.example` for `PRICE_PROVIDER_CONTROL_ENABLED` and the worker retry, backoff and timeout settings.
   - Read the producing functions in `_internal/final/demo/demo_cues.py` (snapshot-503) and `scripts/run_worker_recovery.py` (capture, compensation).
   - Answer three questions: Can each state be produced against the demo stack? Which existing function produces it? What is the worst-case wait to `dead`, computed from the settings?
2. **Group 1 arithmetic.** On paper, pick the seeded commit and the drafts so that, after seeding:
   - the approved draft is still applicable;
   - the live workflow from the cue sheet (draft, analyze, review, revise, apply) still has the cash and holdings it needs.

   Write down the re-baselined starting numbers.
3. **Output.** A short note (one page at most) in `_internal/final/final-design.md`, titled `Seed feasibility check (2026-12-03)`:
   - facts with path and line numbers;
   - the chosen quantities;
   - for FAILED and dead-letter: **go**, or a **cut proposal** with a fallback. Fallbacks: produce dead-letter live during the demo through `run_worker_recovery.py` instead of seeding it, or seed FAILED only.

   No ranked-options table. Log an `issue` only if a source cannot be read.

### Facts already established (carry these into the tickets; do not re-derive them)

- **Logging.**
  - Hook: `finish()` in `service_logging.py:65-75`; `emit()` already takes `level=`; `configure_logger()` hard-codes INFO at line 29.
  - Routes: `/health/live` and `/health/ready` (`clearfolio/routes/health.py`); provider `/health` (`price_provider/app.py:64`). Callers: `clearfolio/routes/request_log.py` and `price_provider/app.py:29`.
  - Behaviour to keep: a 503 readiness response and `<unmatched>` stay at INFO.
  - Tests that break: `tests/test_app_skeleton.py:178-198,211-215`. Env-var limits: `tests/test_compose.py`.
  - Amends D-0025; needs a journal `decision`; no ADR.
- **Runner.** Step order comes from `_internal/learning/final-demo.md` (L7-13, L90-166) and `_internal/final/demo/sequence.md`. Evidence sources:
  - API calls
  - `docker compose exec db psql`
  - `docker compose logs` filtered by requestId
  - `tests/run_races.py`, which replaces the awk filter at final-demo.md:148-162

  Welcome-screen links: workspace :8387, `/docs`, operator view :8388, the passcode hint.
- **Grader startup.** The path is `cp -n .env.example .env && docker compose up -d --build --wait` on port 8000. Stale README lines are L5 and L12. Constraints: `tests/test_submission_package.py` and `tests/test_compose.py` (exactly 4 services).
- **Docs.**
  - README L35-36 and L54-77
  - `docs/workspace-demo.md`
  - `docs/accepted-design.md` L105-107
  - `docs/milestone-brief.md:30`
  - `docs/requirements.md` L29, L99, L157 and the §10 Status column
  - `_internal/learning/final-demo.md` and its editions (method in `_internal/learning/README.md`)

**Checkpoint 1 (owner, quick):** confirm the seed go or cut proposal and the re-baselined numbers. Logging, runner and grader go ahead without a check. Cuts are proposed, never made without the owner's yes.

## Phase B: record the design (replaces `/grill-with-docs`)

- Add a decisions section to `final-design.md` from the table above, plus the Phase A go/no-go results.
- Log journal `decision` entries for the logging exception (amends D-0025), the seed approach and the runner scope. Each cites CP rows (CP-15, CP-16, CP-31 for logging; CP-23, CP-29, CP-33 for demo and seed; CP-14, CP-22i, CP-30 for startup) and CR rows found through the `docs/agents/course-sources.md` ladder. The runner and seed will most likely carry `ENG` with "no implementation example applies".
- No ADR unless Phase A finds a choice that is hard to reverse.

## Phase C: spec (codex-fallback §5 Spec)

- One issue, e.g. "Demo runner, seeded demo states and quiet health probes". Use the seven-section template and the traceability table CP → D → CR. No paths or code. **Do not label it `ready-for-agent`.** Log a journal `decision`.
- **Checkpoint 2 (owner): confirm the test seams.** Proposed seams:
  - Logging: the existing `log_lines` fixture seam (`tests/test_app_skeleton.py:161-172`).
  - Seed: a live check that asserts each state through the API on the demo stack.
  - Runner: a step-catalogue unit test plus a non-interactive `--auto` dry run against the demo stack.
  - Grader: the zip rehearsal plus `tests/test_submission_package.py`.

## Phase D: tickets (codex-fallback §5 Tickets)

Proposed breakdown. **Checkpoint 3: the owner approves the breakdown before anything is published.** Each body: Parent, What to build, Acceptance criteria (each names a CP or DoD item), Blocked by, Requirements, Decisions, Class implementation references. Publish blockers first, with `ready-for-agent`.

1. **Quiet successful health probes** (shipped). Blocked by: none.
   - 2xx probes on the three health routes log at DEBUG. Non-2xx and unmatched requests log at INFO. Other requests are unchanged.
   - Log-level env var in `.env.example` and both compose files.
   - Tests updated and added.
   - Logging wording updated in README, accepted-design §9, milestone-brief and requirements.
2. **Seeded demo states** (internal, `_internal/final/demo/`). Blocked by: none (the order is a preference only).
   - One command, run after `scripts/demo.py --fresh`, produces every Q8 state in group 1 through real flows.
   - Refuses to run against a DB that is not fresh.
   - Prints a state table with links.
   - The grader stack and `scripts/check_dod.py` are unaffected.
3. **Press-space demo runner** (internal). Blocked by: #2.
   - Welcome screen lists every link.
   - Keys space/b/r/q. Every step shows title, why (CP or DoD), action, evidence and link. Browser-cue steps for the workflow.
   - A failed step shows the error and offers retry or skip. The runner never crashes.
   - Stdlib only.
4. **Grader rehearsal and docs alignment** (shipped and internal). Blocked by: #1, #2, #3.
   - The zip rehearsal passes from clean.
   - README quick-start links block; stale lines fixed.
   - `docs/workspace-demo.md` updated.
   - `final-demo.md` rewritten around the runner and the re-baselined numbers, with its editions regenerated.
   - CP status table refreshed with evidence.

## Sol model selection

Use Sol for the main session, both independent reviews and the single delegated rehearsal and docs pass. In the Codex app, select GPT-6.2-Sol at High when offered, or GPT-6.1-Sol at High. For the CLI and nested reviews, explicitly use `gpt-6.1-sol` because the local CLI has previously rejected `gpt-6.2-sol` with `model_not_found` (I-0156). Follow the runbook's explicit `model` and `review_model` overrides for both review axes. If Sol is unavailable, report the blocker.

| Work | Model and effort |
| --- | --- |
| Implementation, verification and ticket reporting | Main Sol session, High |
| Independent Standards and Spec reviews | Sol, High, with explicit CLI overrides |
| #57 grader rehearsal and documentation pass | One Sol run at Medium effort |

Keep one main session for the remaining tickets and report after each ticket. The completed feasibility work, design decisions and tracker setup are recorded above for any fresh session.

**Delegated: one Sol session for grader rehearsal and docs inside #57.** Open it after the main session claims #57 and posts the class-alignment comment. Give it the following brief:

1. **Rehearse.**
   - Run `scripts/package_submission.sh`, extract the zip to a temp dir, follow the README word for word from `docker compose down -v`, then run `scripts/check_dod.py`.
   - Record every friction point in no more than 20 lines.
   - Run the rehearsal **once**. The zip is built from HEAD, so later doc edits do not change runtime behaviour. Links are checked by the test in step 5.
2. **Fix shipped docs, docs only.**
   - In the README: stale lines L5 and L12, a quick-start links block, and the friction fixes.
   - `docs/workspace-demo.md`, re-baselined to the seeded numbers.
   - Anything that needs a code or config change (`.env.example`, compose, scripts) is reported back, not fixed.
3. **Presenter guide.**
   - Rewrite `_internal/learning/final-demo.md` from the runner's step catalogue in the repo, which is the source of truth.
   - Regenerate the .html and .docx editions as `_internal/learning/README.md` describes.
4. **CP status table** (`docs/requirements.md` §10), under one conservative rule. A row's status is raised only when a named test or script shows the evidence; otherwise the row stays as it is and is flagged.
5. **Check.** Run `python3 -m pytest -q tests/test_submission_package.py`.
6. **Return.** Changed files, the friction list, flagged CP rows, code or config items left for the main model, and the test result.

Limits: no commits, no journal entries, no `gh`, no edits outside the files above.

The main model then:
- reads the diff, focusing on the CP table and the README;
- fixes any code or config items the subagent flagged;
- runs the full suite and both reviews;
- writes the journal entries;
- commits `Closes #N` and pushes.

**Why only this one.**
- It is the only step that is large in output (Docker build, DoD run, repo-wide evidence searches) while small in context.
- Every part is checked by a command (the rehearsal itself, `test_submission_package.py`, the full suite) or by a short diff read.
- None of it touches code that runs in the demo.

The logging doc wording in ticket 1 is small, so it stays with the code change.

## Phase E: ticket runs (codex-fallback §2, one at a time, #54 → #57)

- For each ticket: claim (`owner:codex`), post the Class alignment comment, work test-first, review in two `codex exec review` runs, add `ai-correction` entries for fixed findings, add the `Class alignment #N` journal entry, run the full `python3 -m pytest`, make the last commit say `Closes #N`, and push to `main`.
- Write a validation record at `_internal/final/ticket-<N>-validation.md`. Stop and report after each ticket.
- In ticket 4, the rehearsal and doc edits go to the single "grader and docs" subagent (see Model routing). Everything else stays in the main session.
- Expect sandbox denials for `ps`, Chromium and Docker. Journal each as an `issue` and rerun on the host (I-0152 to I-0159 precedent).
- If ticket 3 is not done before the demo, report it right away: the owner falls back to the current cue sheet.

## Out of scope

The report itself, the `final` tag, collaborators, and packaging the final zip (all freeze issue #44). Seeding the grader stack. Changes to the compose service set. New runtime dependencies.

## Verification (end to end)

- `python3 -m pytest` passes after each ticket.
- Logging: idle the grader stack for 60 s, and `docker compose logs api price-provider` shows no probe lines. Stop `db`, and the 503 readiness lines appear. With the log-level env var at DEBUG, the probe lines appear.
- Demo stack: run `scripts/demo.py --fresh`, then the seed command (every Q8 state visible in the workspace and the operator view), then the full runner walk-through, then the `--auto` dry run.
- Grader: build the zip, extract it, follow the README from `docker compose down -v`, and run `scripts/check_dod.py` (destructive; uses `down -v`). All ten checks pass.

## Prompt for Codex

```
Use Codex. Read the Resume here section of _internal/docs/demo-improvements-handoff.md,
then docs/agents/codex-fallback.md. Work in the main checkout on main.
Use Sol for implementation, reviews and the #57 delegated pass. The feasibility,
design, spec and ticket publication are complete. Verify the native GitHub links
and clean-checkout preflight, then run #54 if it is still the first eligible ticket.
Use the issue body's acceptance criteria and carry forward the approved design.
Report the result, tests, commit and remaining blockers after the ticket.
```

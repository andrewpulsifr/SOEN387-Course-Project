# Stage plan: SOEN 387 Phase 2 milestone (Shared Paper Portfolio)

Written Saturday Nov 14, 18:00. Milestone demo: **Monday Nov 16, 4:20–4:35 PM, ER 1162, in person.** Final phase added 2026-11-26: demo and oral defense Dec 1–3, report due **Thu Dec 3, 11:55 PM** (see the final-phase section below).

Each stage starts from this file. A new chat needs only the "Start with" line of its stage.

## Frontend follow-up — 2026-11-15

The owner accepted [spec #21](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/21) and approved the following implementation tickets. This follow-up supersedes the custom-client deferral and Swagger-only frontend choice for this round, adding a same-origin workspace and optional persisted historical comparison. The original service milestone stages below remain the baseline; all ten checks in section 4, the six domain operation URLs, authorization, locking and durable replay requirements still apply. Swagger UI and the curl fallback remain available. Update active submitted scope/demo descriptions as the implementation is delivered, rather than describing planned features as already working.

| Ticket | Deliverable | Blocked by |
| --- | --- | --- |
| [#22](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/22) | Prove real Chromium verification | None |
| [#23](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/23) | Persist reproducible historical scenarios | #22 |
| [#24](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/24) | Launch the isolated demo and inspect portfolios | #23 |
| [#25](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/25) | Draft and reopen saved proposals | #24 |
| [#26](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/26) | Analyze and review saved scenarios | #25 |
| [#27](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/27) | Compare growth and rolling risk accessibly | #26 |
| [#28](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/28) | Commit proposals and replay exact requests | #26 |
| [#29](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/29) | Recover from stale approvals across tabs | #28 |
| [#30](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/30) | Verify the packaged offline demo | #27, #29 |

Each published ticket is self-contained and references parent #21. GitHub's native blocking links control eligibility. Keep the parent spec open and outside `ready-for-agent`; #22 is the first eligible implementation ticket. The owner starts the Claude driver using section 7 after the preparation commits are pushed and `main` is clean and synchronized. Continue sequentially on `main`, with ticket agents committing and the driver checking/pushing. This preparation handoff does not claim a ticket or start implementation.

Keep workspace HTML/CSS/JavaScript in top-level `frontend/` when implemented, with backend Python responsibilities separate and thin same-origin Flask serving/bootstrap. Planning, research and prototype evidence remain in `_internal/frontend/`; learning editions remain in `_internal/learning/`. Ticket #23 copies the reviewed demo fixture into packaged service assets without changing its bytes or the normal v1 default. Runtime code must not read excluded `_internal/` files. [The consolidated frontend findings](../frontend/frontend-design.md) and their evidence register provide supporting context, not extra ticket prerequisites.

## Final phase — source infrastructure — 2026-11-26

The final phase adds the async worker, the outbox, a separately deployed mock price provider, QUEUED/RUNNING/READY/FAILED states, bounded retry, correlation-id logging across the worker, one stability measure, a backward-compatible contract change, the `final` tag, a 5–7 page report and the demo and defense. The requirement authority is outline 4721261 plus proposal pp2–5, registered as the `CP` rows in `docs/requirements.md` section 10. Sections 1–10 below stay as the milestone record.

What an agent has before the final grill:

- **Requirements:** the `CP` register. Row status (`met`, `partial`, `remaining`) is judged against the repository, and a `remaining` row has no proof yet.
- **Evidence:** `CR` rows and a coverage index from `CP` to `CR` in `_internal/course/course-references.md`. Each row says what a passage supports and where it stops, with a `Verified` field (`read` means the original was opened).
- **Sources:** `_internal/course/sources.md` (the final-phase table and authority order), `docs/agents/course-sources.sha256` (aliases and checksums) and `scripts/course_source.py` (`toc`, `find`, `verify`, `hash`, page reads, and `<A2>` reads at the pin).
- **Rules:** `docs/agents/course-sources.md` (authority order, retrieval ladder, claim labels, reuse and gap protocol, duties per stage, conflicts), `docs/agents/class-alignment.md` for ticket runs and `docs/agents/codex-fallback.md` (including Codex runbooks for the design interview, spec and tickets).

Rules for every final-phase stage:

- Evidence conflicting with an accepted ADR or decision never edits it: the grill raises it as a question; the spec and tickets log an `issue` entry and ask the owner; a ticket run implements the accepted decision if it still meets the requirement, or fails to `ready-for-human`.
- Cite only `CR` rows verified against an original, with a claim label no stronger than the row supports. Never cite slides, search hits, catalog rows or extracted text.

Open evidence gaps for the grill (I-0076):

- **CR-72 / CP-26 — Worker recovery.** Is RUNNING persisted before the provider call? How does a replacement worker recover interrupted work and gain ownership while preserving the unique job result?
- **CR-73 / CP-27, CP-34 — Date alignment.** Which dates must be present and identical across price series, which layer validates them before risk calculations, and which failures are terminal?
- **CR-74 / CP-15 — Worker health.** Does the health-check requirement cover the worker? If so, how does it report liveness and readiness, and which dependencies determine readiness?

Source verification is complete except V3-R4 and V3-R5, which were not run (Claude usage limit). V1, V2 and V4-C1 ran in one Codex session (D-0103). V4-C3 passed on `a3f3ecc`: the full suite (676 passed), a silent `verify`, the submission zip and its tests, and the privacy greps. The CR corrections are journaled with fix SHA `a3f3ecc`.

**Next command:** the final `/grill-with-docs`, using the "Start with" line below, with the three gap questions above.

### Final grill and spec

- **Start with:** `/grill-with-docs Grill the final-phase design: worker, outbox, mock price provider, QUEUED/RUNNING/READY/FAILED, bounded retry, correlation ids, stability measure and the contract change. Read docs/agents/course-sources.md, docs/requirements.md section 10 and the section "Final phase — source infrastructure" of _internal/docs/stage-plan.md first. Write _internal/final/final-design.md, modelled on _internal/frontend/frontend-design.md, as the stage record. Ask every fact-finding sub-agent to use scripts/course_source.py and to rely only on CR rows whose Verified field says read. Do not reopen accepted decisions.` Then, in the same chat, `/to-spec`.
- **Agent / model:** Claude. Opus 5.5, high effort. New chat; the spec stays in it.
- **Outputs:** `_internal/final/final-design.md`; ADRs in `docs/adr/` and `GLOSSARY.md` entries as decisions are accepted; journal `decision` entries citing `CP` and `CR`; new `CR` rows for evidence found; the spec issue with a `CP -> D/ADR -> CR` traceability table. The spec issue is not labelled `ready-for-agent`.
- **Human checkpoint:** the grill, then confirming the test seams.

### Final tickets

- **Start with:** `/to-tickets #<final spec issue>` followed by `Follow the ticket rules in the section "Final phase — source infrastructure" of _internal/docs/stage-plan.md. Read docs/agents/course-sources.md first.`
- **Agent / model:** Claude. Opus 5.5, medium effort. New chat.
- **Ticket rules:** vertical slices with native blocking links; each body is self-contained and has Parent, What to build, Acceptance criteria and Blocked by, plus `## Requirements` (`CP` IDs), `## Decisions` (journal `D` or ADR IDs) and `## Class implementation references` (`CR` ID, inline alias locator and labelled Pattern, Application and Adaptation lines). Every acceptance criterion names its `CP` or definition-of-done item. Publish blockers first.
- **Then:** the driver protocol in section 7 runs the tickets. The owner says "use Codex" to run any of these stages from `docs/agents/codex-fallback.md` instead.

## 1. Context

- **Course:** SOEN 387 Web-Based Enterprise Application Design, Fall 2026. Solo founder.
- **Product:** "Shared Paper Portfolio", company ClearFolio. Name things as the pitch does.
- **Demo format:** 15 minutes: up to 5 minutes of talk, then demo and Q&A. Source code ready for review. No slides.
- **Milestone bar (build to this, nothing more):** the course outline's milestone row: "A running service over its published contract: the domain and data layers, the contended resource protected under concurrency, and authentication working." The booking page says the evaluated features are "as specified in the project outline".
- **Deferred to Week 12, and said so in the first sentence of the demo:** async worker, outbox, separately deployed mock price provider, custom client.
- **No instructor milestone brief has been found.** If the Moodle sync finds one, stop and compare it with `docs/requirements.md` before going further.
- **Attention budget:** about 6.5 of 8 hours. Time is never a reason to miss a grading requirement.
- **Understanding:** the owner must be able to explain every decision and every line. The oral defense gates the project mark.

## 2. Paths

| Name | Path |
| --- | --- |
| Repo | `~/Desktop/SOEN387_Cours_Project` (private GitHub remote `SOEN387-Course-Project`) |
| `<Drive>` | `~/Library/CloudStorage/GoogleDrive-*/My Drive/Concordia Files/5th Year/SOEN387` (one account folder matches the glob) |
| Knowledge base | `<Drive>/ChatGPT Workspace/` (follow its `README.md`, `context/catalog.md` and `AGENTS.md`) |
| Assignment 2 | `<Drive>/Assignments/SOEN387-Assignment1/` |
| Milestone material | `~/Desktop/SOEN387_Milestone_Material/` (current outline, proposal, pitch, booking page) |
| Enterprise reference code | `<Drive>/ChatGPT Workspace/40-code-examples/EnterpriseApplicationDesign_CodeBase-main/` (already unzipped) |

Rules:

- Drive is authoritative for sources. Reference them by path; never copy them into the repo.
- Always write `<Drive>` in committed files. The real path contains an email address.
- Ignore the `~/Documents/ChatGPT` copy of the knowledge base.
- The outline in `<Drive>/SOEN387_CourseProject_2026.pdf` is the September "One-Person" edition and is **superseded**. The current one is `SOEN387_CourseProject_2026 (4).pdf` in the milestone material folder.

## 3. Locked decisions

Do not reopen these in the grill. Record them; grill only what section 6 lists as open.

**Stack.** Flask, PostgreSQL, Docker Compose, reusing Assignment 2's structure. The proposal said FastAPI; the switch gets an ADR.

**Contract.** The six operations and the error model from the proposal. `POST …/scenarios` returns **202 with a status URL**, and the scenario is already READY on the first poll. Week 12 swaps the internals without changing the contract.

**Risk analysis.** Computed synchronously from static fixture prices in the repo. Reports mean daily return and volatility, √(w′Σw), for current and proposed holdings over the proposal's 60-return window.

**Concurrency.** Commit locks the portfolio row with `SELECT … FOR UPDATE`, checks the version, and records an idempotency key, as in the proposal.

**Auth.** Signed, expiring bearer tokens with issuer and audience, secret from the environment. A dev-only CLI mints tokens. No login endpoint.

**Seed.** Two groups. Each has one member, **two approvers** and one outsider.

**Front end.** Swagger UI served from the OpenAPI file, assets bundled locally, bearer auth declared in the contract.

**Agents.** Claude builds, strictly sequential on `main`. Codex is a fallback only (section 9).

**Models.**

| Work | Model |
| --- | --- |
| Stage 0, collection, driver session | Sonnet 5.5 |
| Grill, spec, tickets, walkthrough, demo doc | Opus 5.5 |
| Each ticket | Opus 5.5, unless the ticket carries a `model:sonnet` label with a stated reason |
| Fable 5.2 | Only after an Opus attempt failed, and only when the owner picks it in a decision message |

**Skills.** Matt Pocock skills, logic unchanged. `/setup-matt-pocock-skills`, `/grill-with-docs`, `/to-spec`, `/to-tickets`, `/implement` and `/handoff` can only be started by the owner typing them.

**Agent files.**

- `AGENTS.md`: shared rules (stack, layout, test command, commit rules, journal, ticket claiming, course-citation rule, definition of done) plus the setup block. It says any re-run of setup must target `AGENTS.md`.
- `CLAUDE.md`: `@AGENTS.md` plus Claude-only notes.
- No Codex skill bridge.

**Course-citation rule.** The spec and every ticket cite the course chapter or concept they apply, and say how it is extended or changed.

**Tracker.** GitHub Issues. The spec is one issue. Tickets are issues with native blocking links, published blockers first.

**Commits.** Small, per ticket. The last commit of a ticket says `Closes #NN`. No `Co-Authored-By` and no AI attribution of any kind.

**Journal.** `_internal/docs/project-journal.md`, written only through `scripts/journal.py add --type {decision|ai-correction|issue}`. No state files. Every stage logs to it.

**AI corrections.** Every code-review finding that gets fixed becomes an `ai-correction` entry with the ticket number, what was produced, what was wrong, the fix commit SHA, and `found-by: review-agent` or `found-by: human`. Fixes the agent makes during its own review count.

**Decisions.** ADRs in `docs/adr/` for hard-to-reverse choices. Everything else goes in the journal, with a one-line pointer to each new ADR.

## 4. Definition of done

All ten must pass before the walkthrough starts.

1. Race script, three cases:
   - two proposals against limited cash: one 201, one 409, balance stays non-negative
   - one proposal, two different keys: one 201, one 409
   - one key replayed concurrently: one ledger transaction, both callers get it
2. The oversell is reproduced with the protection off, by the mechanism the grill chooses.
3. Idempotent replay returns the stored transaction. The same key with a different request returns 409.
4. 401 for missing, forged, expired and wrong-audience tokens. 403 for a member without the approver role. 404 across groups.
5. Responses validate against the OpenAPI schema with `jsonschema`, as in Assignment 2.
6. Mean and volatility match hand-computed values for one fixture.
7. Two ordered migrations run from clean, and data survives a restart.
8. Debug is off. Invalid input returns the JSON error shape with no stack trace.
9. A test fails if a route module imports the database layer.
10. `docker compose up` works from a clean state.

**Cut order.** Cuts are proposed, never made without the owner's yes. The commit path, the race script and auth are never cut.

1. The restart check in item 7, and item 9.
2. Item 6 reduced to mean return only, still behind the 202 → READY shape.
3. Swagger UI replaced by a curl script for the demo.

## 5. Stages

The original ten stages are merged to eight. Reasons: the scope grill's topics were already locked; `to-spec` only synthesizes the current conversation, so it shares a chat with the grill; both collections now run from the locked scope in one pass.

### Stage 0: Repo and tooling

- **Goal:** a repo where every later stage can run without setup work.
- **Start with:** `Read _internal/docs/stage-plan.md and carry out Stage 0. Stop wherever it says the owner must act.`
- **Agent / model:** Claude only. Sonnet 5.5, medium effort. New chat.
- **Skill:** `/setup-matt-pocock-skills`, typed by the owner.
- **Inputs:** this file; `<Assignment 2>/_internal/docs/journal-workflow.md` and the first 60 lines of `work-journal.md` for the journal convention.
- **Steps, in order:**
  1. `git init -b main`; write `.gitignore` (virtual environments, `__pycache__`, `.env`, build output, `_internal/docs/driver-status.md`, `_internal/driver-logs/`).
  2. Ask the owner, then `gh repo create SOEN387-Course-Project --private --source . --remote origin`. Commit `.gitignore` and this file with no attribution trailer; push.
  3. **Owner types `/setup-matt-pocock-skills`.** Answers: write to `AGENTS.md`; GitHub Issues; default triage labels; single-context domain docs. Neither `AGENTS.md` nor `CLAUDE.md` may exist before this step.
  4. Add the shared rules to `AGENTS.md`. Create `CLAUDE.md`.
  5. Write `.claude/settings.json`: attribution off, and a permission allowlist for `git`, `gh`, `docker`, `pytest`, `python` and edits inside the repo. Show the owner the list before writing it.
  6. Build `scripts/journal.py` with tests. An `ai-correction` entry requires ticket, produced, fault, fix SHA and found-by.
  7. Build `scripts/run-tickets.sh` to the driver protocol in section 7. Test `--next` against an empty queue.
  8. Create labels `owner:claude`, `owner:codex`, `model:sonnet`.
  9. Make one agent commit and confirm with `git log -1 --format=%B` that it has no attribution trailer.
- **Outputs:** `AGENTS.md`, `CLAUDE.md`, `docs/agents/*.md`, `.claude/settings.json`, `scripts/journal.py`, `tests/test_journal.py`, `scripts/run-tickets.sh`, first journal entries, pushed `main`.
- **Human checkpoint:** approve the repo creation; run the setup skill; approve the allowlist.
- **Attention:** 20 minutes.

### Stage 1: Collection

- **Goal:** everything the grill needs, in four short files.
- **Start with:** `Read _internal/docs/stage-plan.md and carry out Stage 1.`
- **Agent / model:** Claude only. Sonnet 5.5, medium effort. New chat.
- **Skills:** `moodle-file-ingest` for the four PDFs; `research` for the class-material lookup.
- **Inputs:**
  - the four PDFs in the milestone material folder (`pypdf` is installed for extraction)
  - the knowledge base, including the enterprise reference code
  - Assignment 2: `_internal/docs/work-journal.md`, `assignment2-spec.md`, `assignment2-design.md`, `class-code-patterns.md`, `testing-workflow.md`, `_internal/scratch/assignment2-tickets/`, `deliverables/assignment2/`
- **Outputs:**
  - Drive: the four PDFs ingested; the knowledge base catalog updated by its own rules
  - `_internal/course/sources.md`: each source's `<Drive>` path and what it is authoritative for; the September outline marked superseded
  - `docs/requirements.md`: the milestone row, the booking page's demo rules, the full skeleton, technical requirements and rubric, the proposal's six operations and error codes, the deferral list
  - `_internal/course/course-references.md`: for contract (ch. 2–3), layers (ch. 5–6), concurrency (ch. 7), auth (ch. 8) and persistence (ch. 6–7), where the pattern is in the notes and the reference code
  - `_internal/course/workflow-reuse.md`: what carries over from Assignment 2 and why (compose file, migration runner, `jsonschema` conformance, ticket shape, citation rule)
- **Human checkpoint:** approve the Drive writes when prompted at the start. Skim the deferral list.
- **Attention:** 5 minutes. Runs unattended for about 30.

### Stage 2: Grill and spec

- **Goal:** every open design decision settled and published as one spec issue.
- **Start with:** `/grill-with-docs Grill the service design for the milestone. Read _internal/docs/stage-plan.md sections 3, 4 and 6 and the four files in docs/ first. Do not reopen locked decisions.` Then, in the same chat, `/to-spec`.
- **Agent / model:** Claude only. Opus 5.5, high effort. New chat; the spec stays in it.
- **Inputs:** the four stage 1 files; sections 3, 4 and 6 of this file.
- **Outputs:**
  - ADRs in `docs/adr/`: stack switch, locking strategy, token scheme, synchronous analysis behind the 202 contract
  - `GLOSSARY.md`
  - the spec issue, labelled `ready-for-agent`, with course citations
  - `docs/milestone-brief.md`: one page of scope, features shown and deferred items
  - journal `decision` entries pointing to each ADR
- **Human checkpoint:** the grill itself, then confirming the test seams `to-spec` proposes.
- **Attention:** 65 minutes.

### Stage 3: Tickets

- **Goal:** the spec broken into issues the driver can run unattended.
- **Start with:** `/to-tickets #<spec issue>` followed by `Follow the build order and ticket rules in _internal/docs/stage-plan.md, Stage 3.`
- **Agent / model:** Claude only. Opus 5.5, medium effort. New chat.
- **Inputs:** the spec issue, ADRs, `GLOSSARY.md`, `_internal/course/course-references.md`.
- **Ticket rules:**
  - Build order: (1) OpenAPI contract, Flask skeleton, Compose, README run instructions; (2) migrations and seed; (3) auth; (4) proposal create and the reads; (5) naive commit with the reproduced oversell; (6) locking, version check, idempotency and the three-case race script; (7) scenario; (8) conformance and hardening; (9) Swagger UI; (10) `scripts/check_dod.sh`, which runs all ten checks.
  - Every ticket cites its course chapter and lists acceptance criteria taken from section 4.
  - Add `model:sonnet` only with a one-line reason in the ticket. Otherwise the ticket runs on Opus.
- **Outputs:** issues with native blocking links, labelled `ready-for-agent`.
- **Human checkpoint:** approve the breakdown.
- **Attention:** 20 minutes.

### Stage 4: Implement

- **Goal:** all tickets closed on a green `main` by the freeze.
- **Start with:** `Read _internal/docs/stage-plan.md. You are the driver: follow section 7. Send a test push first, then run the first ticket while I watch.`
- **Agent / model:** Claude only. Driver session on Sonnet 5.5 in the desktop app, **Remote Control on**. Each ticket runs in a fresh headless Opus context. New chat.
- **Skill:** `/implement`, started by the script.
- **Inputs:** the ticket issues; `scripts/run-tickets.sh`.
- **Outputs:** commits on `main`, closed issues, `ai-correction` entries, `_internal/docs/driver-status.md`.
- **Human checkpoint:** watch the first ticket end to end and confirm the test push reached the phone. After that, answer decision messages.
- **Attention:** 15 minutes at the start, then three 15-minute check-ins on Sunday.
- **Freeze:** Sunday 6:00 PM. After it, the only tickets that start are fixes for failed stage 5 checks.

### Stage 5: Verify

- **Goal:** all ten checks pass from a clean state.
- **Agent / model:** the driver session continues; no new chat, because failures go back through the same queue.
- **Steps:** `docker compose down -v`, then `scripts/check_dod.sh`. Each failure becomes an issue and runs through the driver on Opus. Repeat until green.
- **Outputs:** a journal entry with the check results and the verified commit SHA.
- **Human checkpoint:** approve any cut the driver proposes.
- **Attention:** 30 minutes. Done by Sunday 8:00 PM.

### Stage 6: Walkthrough

- **Goal:** the owner can explain and change any part of the code.
- **Start with:** `Read _internal/docs/stage-plan.md and carry out Stages 6 and 7. Write the walkthrough first.`
- **Agent / model:** Claude only. Opus 5.5, medium effort. New chat, shared with stage 7 because both need the whole codebase read once.
- **Inputs:** the verified commit, ADRs, `GLOSSARY.md`, the journal, the spec issue.
- **Output:** `docs/code-walkthrough.md` (now `_internal/learning/code-walkthrough.md`):
  - one commit request traced through every layer, with file and line references
  - one rejected request (401, 403, 404) traced the same way
  - what the row lock, the version check and the idempotency record each prevent
  - three live-change drills, each with the files to touch and a test that proves it: add a response field, tighten an authorization check, change the isolation level
  - a list of questions the owner should be able to answer
- **Human checkpoint:** read it; do the three drills on throwaway `drill/*` branches that are never merged; ask about anything unclear in that chat. A code fault found here becomes an issue and an `ai-correction` entry with `found-by: human`.
- **Attention:** 60–90 minutes, Sunday night.

### Stage 7: Demo prep

- **Goal:** a demo that runs with no network and opens with the deferral.
- **Agent / model:** same chat as stage 6. Opus 5.5.
- **Output:** `docs/milestone-demo.md` (now `_internal/learning/milestone-demo.md`):
  - the opening sentence on what moved to Week 12 and why
  - a 5-minute talk outline: product, architecture, hardest problem
  - the demo script: clean start → seed → tokens → authorize in Swagger UI → proposal → scenario 202 to READY → commit → oversell reproduced → race prevented, three cases → 401, 403, 404 and a forged token → idempotent replay
  - likely questions with answers drawn from the journal and ADRs
  - a pre-flight list: images pulled, full run with Wi-Fi off, curl fallback ready
- **Human checkpoint:** one rehearsal Monday late morning with Wi-Fi off. Then tag the commit `milestone` and push the tag.
- **Attention:** 45 minutes.

## 6. Open decisions for the stage 2 grill

- Module layout that matches the three layers, starting from Assignment 2's structure.
- Idempotency semantics and the error model's exact shape for each status code.
- Why both a row lock and a version check, and the isolation level.
- How the oversell is reproduced: an environment flag, a git tag, or test-only code.
- The three race cases: starting cash, quantities and the expected response for each caller.
- Token scheme: algorithm, claims, and whether the role comes from the token or the database.
- Fixture format, the n versus n−1 conventions from the proposal, and who computes the expected values independently.
- What goes in migration 1 and migration 2 now that the outbox moves to Week 12.
- Whether health endpoints are in the milestone.
- How the layering test detects a violation.

## 7. Driver protocol

**`scripts/run-tickets.sh --next`** runs one ticket:

1. `git pull --ff-only`; record the starting SHA.
2. Pick the lowest-numbered open issue labelled `ready-for-agent` with no `owner:*` label and no open blockers.
3. Add `owner:claude` and comment "claimed by claude".
4. Run `claude -p "/implement #N"` from the repo root (resolve the binary with `command -v claude`, falling back to `~/.local/bin/claude`, which is not on the owner's login PATH), under `caffeinate -i`, on Opus, or on Sonnet if the issue has `model:sonnet`. Log to `_internal/driver-logs/N.log`.
5. Run the full test suite. Check that the last commit says `Closes #N`.
6. **Pass:** push, confirm the issue closed, append a line to `_internal/docs/driver-status.md`.
7. **Fail:** move the attempt to branch `failed/N` (commit any uncommitted work there), reset local `main` to the starting SHA, push nothing. Swap `ready-for-agent` for `ready-for-human` and comment the failing output.
8. Exit codes: `0` passed, `10` failed, `20` queue empty, `21` only blocked tickets remain, `30` usage limit or other tool error.

`--retry N [--model <id>]` clears the failure labels and reruns ticket N, telling the agent that the earlier attempt is on `failed/N` and its output is in the issue.

In driver runs the agent commits but does not push; the script pushes after its checks.

**The driver session** repeats: run `--next` in the background, read the result, start the next.

- It never retries, escalates or cuts on its own.
- After a failure it keeps running tickets the failed one does not block.
- After each ticket it projects the finish time from the average ticket duration. If the projection passes the freeze, it sends a cut proposal.
- On exit code `30` it stops the queue and notifies.

**Decision message.** The push is one line, under 200 characters, naming what needs a reply. The session message behind it has:

- what failed or why a cut is proposed, with the failing output excerpt
- tickets done, tickets left, hours to the freeze
- each option and its consequence: retry on Opus, escalate to Fable, leave for the owner, skip, or cut
- a recommendation

The owner replies with the option name, from the phone or the Mac. The same session, the status file, the logs and the issues are all readable on the Mac.

## 8. Timeline

| When | Stage | Owner |
| --- | --- | --- |
| Sat 18:10–19:00 | 0 Setup | 20 min |
| Sat 19:00–19:35 | 1 Collection | 5 min, then unattended |
| Sat 19:35–20:45 | 2 Grill and spec | 65 min |
| Sat 20:45–21:15 | 3 Tickets | 20 min |
| Sat 21:15–22:00 | 4 Driver start, first ticket | 15 min |
| Sat 22:00 – Sun 18:00 | 4 Implement | unattended; check-ins Sun 10:00, 14:00, 17:00 (15 min each) |
| Sun 18:00 | Freeze | |
| Sun 18:00–20:00 | 5 Verify | 30 min |
| Sun 20:00–21:30 | 6 Walkthrough | 60–90 min |
| Sun night | 7 Demo doc | unattended |
| Mon 11:00–11:45 | Rehearsal, `milestone` tag | 45 min |
| Mon 16:20 | Demo | |

Planned attention is about 5.5 hours. The remaining hour covers decision messages.

## 9. Owner's manual steps

Before stage 0:

- Run `~/.local/bin/claude update` (the terminal CLI must be 2.1.139 or newer; `claude` alone is not on the login PATH).
- Start Docker Desktop.
- Keep the Mac plugged in with the lid open until Sunday night.
- Sign in to the Claude phone app with the same account and allow notifications.

During the stages:

- Stage 0: approve the repo creation, type `/setup-matt-pocock-skills`, approve the allowlist.
- Stage 1: approve the Drive writes.
- Stage 2: type `/grill-with-docs …`, then `/to-spec`.
- Stage 3: type `/to-tickets #<spec issue>`.
- Stage 4: start the driver chat on Sonnet, turn on Remote Control, watch the first ticket.
- Monday morning: check the Moodle forum for a room change.

At the final freeze in December: add the instructor and TA as collaborators.

**Codex fallback.** Use it only if Claude hits a usage limit and the owner says so. Codex works in `~/Desktop/SOEN387_Cours_Project-codex` and follows `docs/agents/codex-fallback.md` (activate, run one ticket, return to Claude).

## 10. Risks

| Risk | Cover |
| --- | --- |
| `/implement` does not start in a headless run | Found on the supervised first ticket. Fallback prompt: "Read and follow the `implement` SKILL.md in the plugin cache for issue #N." Last resort: the owner starts each ticket in the app. |
| Usage limit overnight | Exit code `30` stops the queue and pushes a notification. Codex fallback on the owner's say. |
| Phone push does not arrive | Tested before the first ticket. Mac banners and the fixed check-ins still work. |
| Grader holds the proposal's Week 9 promises | The demo opens with the deferral; the contract already has the 202 shape; `docs/milestone-brief.md` quotes the outline row. |
| Tickets unfinished at the freeze | Build order puts the graded core first; cut order in section 4; the owner approves each cut. |
| Owner cannot explain the code | Stage 6 walkthrough and drills; ADRs, glossary and journal. |
| No network in ER 1162 | Bundled Swagger UI, pre-pulled images, rehearsal with Wi-Fi off, curl fallback. |
| An instructor brief appears late | Compare with `docs/requirements.md`; raise differences with the owner before anything else. |
| A failed ticket leaves `main` red | Failed attempts move to `failed/N`; only green work is pushed. |

# Project journal

Written only through `scripts/journal.py add`. Do not edit by hand.

## D-0001 · decision · 2026-11-14 18:10

- **Stage:** 0
- **Title:** Stage 0 scaffolding
- **Decision:** Repo, agent files, journal script and ticket driver built per stage plan; settings allow git, gh, docker, pytest, python and in-repo edits with attribution off
- **Reason:** Later stages need the journal and driver working without repair

## D-0002 · decision · 2026-11-14 18:10

- **Stage:** 0
- **Title:** Driver refuses a dirty tree and parks interrupted work
- **Decision:** run-tickets.sh exits 30 on a dirty tree or off main, and on a usage limit saves work to interrupted/N and frees the claim
- **Reason:** Step 7 resets main to the start SHA, which would destroy uncommitted work; exit 30 must not lose an attempt

## I-0001 · issue · 2026-11-14 18:10

- **Stage:** 0
- **Title:** Environment prerequisites
- **Body:** At start claude was 2.1.87 (needs 2.1.139+) and docker info failed; owner updated claude to 2.1.325. Docker Desktop must be running before Stage 4 and check_dod.sh

## D-0003 · decision · 2026-11-14 18:17

- **Stage:** 1
- **Title:** Stage 1 collection: docs written before Drive ingestion
- **Decision:** Wrote docs/sources.md, requirements.md, course-references.md and workflow-reuse.md first; Drive ingestion of the four PDFs runs after, because a complete Drive inventory costs about 8 connector calls per pass and the grill depends only on the docs.
- **Reason:** Critical path is the grill at Stage 2. Ingestion is bookkeeping that needs one fresh inventory per write.

## I-0002 · issue · 2026-11-14 18:17

- **Stage:** 1
- **Title:** Chapter 8 notes and slides not yet in the knowledge base
- **Body:** Moodle activities 4709967 (chapter8.pdf) and 4709968 (slides) are staged by the Moodle sync but held as route_hold from a partial 2026-11-07 scan. docs/course-references.md cites the staged copy. The Ch. 8-9 file under 90-review-needed covers Python and Flask and is excluded.

## I-0003 · issue · 2026-11-14 18:17

- **Stage:** 1
- **Title:** Demo booking page asks for an email one day ahead for online sessions
- **Body:** The booking page says online sessions need an email at least one day before or the team is marked absent. The slot (Mon 2026-11-16, ER 1162.00) is in person; the owner should confirm whether the rule applies. No instructor milestone brief was found; the outline's milestone row is the bar.

## D-0004 · decision · 2026-11-14 18:41

- **Stage:** 1
- **Title:** Stage 1 Drive ingestion complete
- **Decision:** Ingested the four milestone PDFs into the SOEN387 Drive collection: three added to 00-course-admin/project with receipts, the (4) outline linked as an exact existing copy; catalog.md gained a dated intake section
- **Reason:** Owner approved the Drive writes. Each write went plan, fresh Opus review, prewrite, create, readback, receipt. The project route needed a reviewed register-route first because config had no verified record for it. create_file could not read the runtime staging path, so byte-identical copies (hash checked) in the scratchpad were uploaded. catalog.md was appended through the Drive for desktop mirror because the connector cannot edit file content; the original bytes were verified unchanged and Drive keeps the prior revisions.

## D-0005 · decision · 2026-11-14 19:07

- **Stage:** 2
- **Title:** Record the locked Flask stack
- **Decision:** Recorded the existing Flask, PostgreSQL and Docker Compose choice in ADR-0001; the stack remains closed in the grill.
- **Reason:** Stage plan section 3 selects the understood Assignment 2 structure over the proposal FastAPI choice.
- **ADR:** docs/adr/0001-flask-stack.md

## D-0006 · decision · 2026-11-14 19:07

- **Stage:** 2
- **Title:** Record the locked scenario implementation
- **Decision:** Recorded synchronous fixture analysis behind the unchanged 202 status-resource contract in ADR-0002; recorded established domain terms in GLOSSARY.md.
- **Reason:** Stage plan section 3 defers the worker, outbox and separate provider while preserving the published interaction.
- **ADR:** docs/adr/0002-synchronous-scenario-analysis.md

## I-0004 · issue · 2026-11-14 19:07

- **Stage:** 2
- **Title:** Course source checks refine the grill inputs
- **Body:** Inspected the cited notes and reference code. Chapter 3 teaches stored success and error replay plus stated retention; request identity and stored-failure policy remain open. Assignment 2 REPEATABLE_READ applies to snapshot reads, not its command unit of work. Chapter 7 reference idempotency is outside the command transaction; the Assignment 2 atomic pattern is needed for the same-key race. Updated docs/course-references.md with those distinctions. Proposal section 9 already fixes mean divisor 60 and variance/covariance divisor 59.

## D-0007 · decision · 2026-11-14 19:33

- **Stage:** 2
- **Title:** Round 1: layer boundaries and module layout
- **Decision:** Accepted clearfolio app composition root, routes, services, pure domain and risk modules, repository seam, PostgreSQL adapter, auth and validation. Services return protocol-free outcomes; routes translate HTTP. An AST check covers forbidden database imports including aliases and relative imports.
- **Reason:** Owner accepted Q1; this adapts Assignment 2 to Chapter 5 protocol-free services and the locked three-layer rule.

## D-0008 · decision · 2026-11-14 19:33

- **Stage:** 2
- **Title:** Round 1: portfolio lock and version semantics
- **Decision:** Accepted READ COMMITTED commit transactions, row locking plus expected-version validation, atomic state and idempotency writes, and whole-transaction retries at most three times for recognized serialization/deadlock aborts.
- **Reason:** Owner accepted Q3; the lock protects the commit transaction and the version protects approval across requests.
- **ADR:** docs/adr/0003-portfolio-lock-and-version.md

## D-0009 · decision · 2026-11-14 19:33

- **Stage:** 2
- **Title:** Round 1: token identity and database authorization
- **Decision:** Accepted HS256 with a random environment secret of at least 32 bytes, required sub/iss/aud/iat/exp, one-hour CLI tokens, and current database membership/role checks on protected operations and replay.
- **Reason:** Owner accepted Q2; one service shares minting and verification authority while authorization reflects current group membership.
- **ADR:** docs/adr/0004-token-identity-and-database-authorization.md

## D-0010 · decision · 2026-11-14 19:33

- **Stage:** 2
- **Title:** Round 1: exact request identity and durable replay
- **Decision:** Accepted group-scoped keys identifying method, proposal path and raw body bytes, excluding token bytes. Store authorized business successes/failures atomically; exclude malformed, authentication, authorization, hidden-resource and infrastructure failures. Reauthorize replay for any current group approver; retain keys for database lifetime; repaired requests use new keys.
- **Reason:** Owner accepted Q5; replay freezes the original status/body and key reuse with a different request returns 409.
- **ADR:** docs/adr/0005-durable-idempotency-outcomes.md

## D-0011 · decision · 2026-11-14 19:33

- **Stage:** 2
- **Title:** Round 1: deterministic unprotected oversell
- **Decision:** Accepted a test-only harness running the real HTTP service with an unsafe persistence adapter and isolated database. A post-read barrier lets two CAD80 commits read CAD100 before stale writes; two ledger debits total CAD160 while displayed cash is CAD20. Nonnegative database constraints remain.
- **Reason:** Owner accepted Q4; ledger reconciliation exposes the lost update deterministically even when nonnegative checks pass.

## D-0012 · decision · 2026-11-14 19:33

- **Stage:** 2
- **Title:** Round 1: fixtures and arithmetic
- **Decision:** Accepted positive whole shares, integer-cent ledger arithmetic, versioned JSON fixtures with explicit dates and decimal-string CAD prices, final aligned fixture date for valuation and execution, and independently derived rational expected values for owner review. Mean divisor60 and variance/covariance divisor59 follow the proposal.
- **Reason:** Owner accepted Q6; exact money arithmetic and shared valuation prices keep scenario and commit consistent.

## D-0013 · decision · 2026-11-14 19:33

- **Stage:** 2
- **Title:** Round 1: milestone health endpoints
- **Decision:** Accepted /health/live for process liveness and /health/ready for database access plus completed migrations, returning 503 until ready; database checks go through services.
- **Reason:** Owner accepted Q7; this retains the proposal health promise and follows the inspected Chapter 11 reference code.

## I-0005 · issue · 2026-11-14 19:33

- **Stage:** 2
- **Title:** Correct the 202 course attribution
- **Body:** Direct inspection of Chapter 2 and Chapter 3 notes and the reference listings found no standalone 202/Location/status-resource teaching or example. Chapter 3 section3.5 discusses stateful operations and workflows. The proposal PDF p3 section6 supplies the 202/status-URL requirement. Corrected docs/course-references.md and ADR-0002; header and body details remain a contract completion.

## D-0014 · decision · 2026-11-14 19:37

- **Stage:** 2
- **Title:** Independent risk oracle derived
- **Decision:** Recorded docs/risk-fixture-oracle.md using 61 alternating A/B prices, exact rational 60-return means and sample covariance, and current/proposed portfolio mean and volatility. Recomputed the derivation independently with Fraction and 50-digit Decimal arithmetic without importing production code.
- **Reason:** Implements the independent expected-value derivation accepted in Q6; the owner reviews the derivation during the walkthrough.

## D-0015 · decision · 2026-11-14 19:57

- **Stage:** 2
- **Title:** Round 2: error catalog and commit precedence
- **Decision:** Accepted one error envelope with code/message and currentVersion only for version conflicts. Codes: 400 INVALID_REQUEST; 401 UNAUTHORIZED; 403 FORBIDDEN; 404 NOT_FOUND; 409 PROPOSAL_ALREADY_COMMITTED, STALE_PORTFOLIO, SCENARIO_MISMATCH, SCENARIO_NOT_READY, STALE_SCENARIO, INSUFFICIENT_CASH, INSUFFICIENT_SHARES, IDEMPOTENCY_KEY_REUSED; 422 INVALID_TRADE; 500 INTERNAL_ERROR; 503 NOT_READY or SERVICE_UNAVAILABLE. Authenticate/authorize, validate, claim/replay key, lock portfolio, reload/check proposal resolved state, check expected version, scenario relationship/state/version, then cash/shares and atomic writes. Roll back a fresh key placeholder for excluded failures.
- **Reason:** Owner approved Q8. Stable codes identify recovery; replay precedes mutable business-state checks and committed-before-stale precedence distinguishes the race cases.

## D-0016 · decision · 2026-11-14 19:57

- **Stage:** 2
- **Title:** Round 2: scenario lifecycle and GitHub freshness comparison
- **Decision:** Accepted preserved proposal trade terms/draft version, multiple READY scenarios with preserved inputs/results, any linked current-version READY scenario eligible, deterministic latest summary and historical reads, read-only REPEATABLE READ input snapshots with calculation after release, and 202 scenarioId/statusUrl plus matching Location and first-poll READY. Drafts reserve no resources; infeasible analysis returns 409 and committed proposals reject new analysis. GitHub review supports explicit fresh scenario/review/new-key commit rather than automatic acceptance or a queue.
- **Reason:** Owner approved Q9 with a requested GitHub comparison. Official docs distinguish behind/conflicting, configurable freshness/review checks and queue validation. Global cash/weights make fresh portfolio review appropriate; existing six operations suffice.
- **ADR:** docs/adr/0006-refresh-analysis-and-approval.md

## D-0017 · decision · 2026-11-14 19:57

- **Stage:** 2
- **Title:** Round 2: two migrations and non-destructive startup seed
- **Decision:** Accepted migration1 users(subject), groups, member/approver memberships, portfolios, holdings, proposals and ledger transactions; migration2 scenarios, durable idempotency outcomes and scenario foreign keys. Keep nonnegative balances, positive quantities, group-consistent relationships, unique memberships/holdings and group/key uniqueness. Apply both migrations under the migration protocol before atomic first-start seeding or serving. Eight subjects represent member, two approvers and outsider per group; outsiders have no membership. Preserve existing state on restart; fail clearly on unexpected partial initialization.
- **Reason:** Owner accepted Q10 except the one-transaction-per-proposal schema restriction. Users close the proposal migration-list omission and startup adapts Assignment 2 without destructive reseeding.

## D-0018 · decision · 2026-11-14 19:57

- **Stage:** 2
- **Title:** Round 2: allow future proposal-to-many transaction association
- **Decision:** Each ledger transaction has its own primary key and a non-unique group-consistent proposal foreign key; do not add UNIQUE(proposal_id). The milestone service still resolves a proposal once: acquire the portfolio lock, reload DRAFT state, create one ledger transaction and mark COMMITTED atomically. Distinct-key later commits return 409 and same-key requests replay. Future multiple-transaction execution semantics are deferred.
- **Reason:** Owner explicitly loosened Q10 cardinality for future support while requesting a minimum current model. Chapter6 section6.5 p11 and the reference reservation-to-event FK demonstrate the mapping. This deliberately adapts proposal p3 section5 and relies on the guarded service path for the current one-execution invariant.

## D-0019 · decision · 2026-11-14 19:57

- **Stage:** 2
- **Title:** Round 2: simple historical risk comparison
- **Decision:** Accepted Q11 recommendation under the simplicity condition. Risk is daily historical portfolio volatility; diversification is expressed through holdings/weights and current/proposed volatility, with no additional score. Calculate 60 fixed-weight portfolio returns, their mean and sample standard deviation; this is algebraically identical to w-prime Sigma w and uses no CAPM or fitted factors. Record finite daily-decimal verification against the independent oracle with absolute tolerance 1e-12.
- **Reason:** The proposal section9 defines a fixed-weight historical comparison. Direct weighted-return arithmetic satisfies the accepted condition and the published formula without adding a financial model.

## D-0020 · decision · 2026-11-14 20:05

- **Stage:** 2
- **Title:** Round 3: exact concurrency cases accepted
- **Decision:** Owner accepted Q12. Each protected case uses fresh disposable state with CAD100 cash, no shares, version0, and BUY8 C at CAD10 with READY version0 scenarios. Two proposals/different keys yield one201 and one409 STALE_PORTFOLIO currentVersion1; one proposal/two keys yields one201 and one409 PROPOSAL_ALREADY_COMMITTED; same group/path/raw body/key yields two identical stored201 results. Each ends cash20, C8, version1, one ledger transaction; durable key outcomes are2,2,1. The unsafe two-proposal control accepts both trades and records160 spending while stale writes leave cash20. Recorded full evidence design in docs/concurrency-evidence.md and updated the brief and oracle.
- **Reason:** Completes the remaining section6 open decision without reopening locked scope; winner identity is nondeterministic but response sets and durable invariants are fixed.

## D-0021 · decision · 2026-11-14 20:06

- **Stage:** 2
- **Title:** Grill design frontier exhausted
- **Decision:** All ten open-design topics in stage-plan section6 now have accepted answers across Q1-Q12, including the explicit future one-to-many schema adaptation. Saved six ADRs, GLOSSARY.md, the milestone brief, concurrency evidence and independent risk oracle; updated course locators against the original notes. Final shared-understanding confirmation remains the handoff checkpoint before the owner invokes /to-spec in this chat.
- **Reason:** The grill has no remaining independent design question. The next owner-invoked skill synthesizes the accepted design and proposes its test seams; this journal entry does not start the spec or implementation.

## D-0022 · decision · 2026-11-14 20:14

- **Stage:** 2
- **Title:** Retain proposal transaction uniqueness until future expansion
- **Decision:** Supersedes D-0018 and the non-unique-schema portion of D-0021: retain UNIQUE(proposal_id) on ledger transactions for the milestone, alongside independent transaction IDs, group-consistent relationships, the portfolio lock and post-lock proposal state check. Add an explicit note that a future migration will remove proposal uniqueness when multiple transactions per proposal are supported. Updated the glossary, brief, concurrency evidence, course references and ADR-0003.
- **Reason:** Owner clarified: keep uniqueness now and defer its removal for future multiple-transaction support. The accepted race outcomes and idempotency-key uniqueness remain in force.
- **ADR:** docs/adr/0003-portfolio-lock-and-version.md

## I-0006 · issue · 2026-11-14 22:30

- **Stage:** 2
- **Title:** Stage 2 grill ran in Codex
- **Body:** The stage plan assigns the Stage 2 grill to Claude on Opus with Codex as fallback only; the grill ran in Codex. A gap review in Claude then closed the undecided items and wrote docs/accepted-design.md.

## D-0023 · decision · 2026-11-14 22:30

- **Stage:** 2
- **Title:** Gap review B1: seeded group state
- **Decision:** Group 1 starts with one A and CAD100 at version 0, matching docs/risk-fixture-oracle.md; group 2 starts with CAD100 and no shares.
- **Reason:** Owner accepted B1; the demo scenario reproduces the oracle.

## D-0024 · decision · 2026-11-14 22:30

- **Stage:** 2
- **Title:** Gap review B2: where protected races run
- **Decision:** The three protected race cases run in the same test-only harness as the unsafe control, starting the real HTTP service against a disposable database in the Compose PostgreSQL instance and re-creating state per case; the demo database is never touched.
- **Reason:** Owner accepted B2; each case needs fresh CAD100 / version 0 state.

## D-0025 · decision · 2026-11-14 22:30

- **Stage:** 2
- **Title:** Gap review B3: minimal structured logs
- **Decision:** Build one JSON log line per request with a request id echoed in a response header; never log tokens.
- **Reason:** Owner accepted B3; covers the outline's structured-log item at minimal scope.

## D-0026 · decision · 2026-11-14 22:30

- **Stage:** 2
- **Title:** Gap review B4: narrow retry to deadlock
- **Decision:** Retry the commit transaction at most three times for deadlock (SQLSTATE 40P01) only; serialization failures cannot occur under READ COMMITTED.
- **Reason:** Owner accepted B4; every code path is explainable.
- **ADR:** docs/adr/0003-portfolio-lock-and-version.md

## D-0027 · decision · 2026-11-14 22:30

- **Stage:** 2
- **Title:** Gap review B5-B9: error and edge-case rules
- **Decision:** B5 missing or malformed Idempotency-Key is 400 INVALID_REQUEST, nothing stored. B6 400 for schema failures, 422 INVALID_TRADE for schema-valid untradable requests. B7 scenario creation returns 409 INSUFFICIENT_CASH/INSUFFICIENT_SHARES or PROPOSAL_ALREADY_COMMITTED. B8 valid token with unknown sub gets 404 NOT_FOUND on group resources. B9 zero-value portfolio scenario is unreachable because feasibility runs before calculation; a test asserts the ordering.
- **Reason:** Owner accepted B5 to B9; recorded in docs/accepted-design.md sections 2 and 3.

## D-0028 · decision · 2026-11-14 22:43

- **Stage:** 2
- **Title:** Spec published as issue #1
- **Decision:** Published the milestone spec as issue #1 (ready-for-agent) from the accepted design, ADR-0001 to ADR-0006 and D-0005 to D-0027. Owner confirmed test seams: the HTTP seam over the composition-root app and a disposable Compose PostgreSQL database (also run as a live process for races, conformance and restart), plus pure risk/domain function tests; the repository seam only hosts the test-only unsafe adapter. Database-backed tests fail clearly, never skip, when PostgreSQL is unreachable.
- **Reason:** to-spec synthesizes the grill outcome; a failing pure math test localizes formula faults, and skipping DB tests would let the driver push unverified tickets

## D-0029 · decision · 2026-11-14 23:23

- **Stage:** 3
- **Title:** Framework HTTP errors mapped into the locked catalog
- **Decision:** 405 wrong method returns 404 NOT_FOUND; 413 oversized body and 415 wrong content type return 400 INVALID_REQUEST. A catch-all in the skeleton renders every framework error in the envelope, so no status outside the contract is returned.
- **Reason:** Owner chose to keep the locked error catalog (D-0015) unchanged rather than add 405/413/415 codes; review finding 6.

## D-0030 · decision · 2026-11-14 23:23

- **Stage:** 3
- **Title:** When SERVICE_UNAVAILABLE (503) fires
- **Decision:** Commit returns 503 SERVICE_UNAVAILABLE after the third deadlock retry, with the idempotency key left unbound. Any group operation returns 503 SERVICE_UNAVAILABLE when the database is unreachable.
- **Reason:** The catalog listed 503 SERVICE_UNAVAILABLE with no trigger and retry exhaustion had no defined response; owner accepted review finding 7.
- **ADR:** docs/adr/0003-portfolio-lock-and-version.md

## D-0031 · decision · 2026-11-14 23:23

- **Stage:** 3
- **Title:** Idempotency-Key format locked
- **Decision:** Idempotency-Key is 1-128 characters of [A-Za-z0-9_-], schema pattern ^[A-Za-z0-9_-]{1,128}$; anything else is 400 INVALID_REQUEST.
- **Reason:** The design never fixed a format and tickets test malformed keys; owner accepted review finding 17.
- **ADR:** docs/adr/0005-durable-idempotency-outcomes.md

## D-0032 · decision · 2026-11-14 23:23

- **Stage:** 3
- **Title:** Stage 3 ticket order departs from the build order
- **Decision:** 21 finer tickets. Scenario precedes commit, idempotency precedes the row lock, and pure fixture, trade and risk work is split out; the layering test moves to right after the skeleton. Spec #1 lost ready-for-agent so the driver cannot claim it.
- **Reason:** Commit's check order and all race cases need a READY scenario; race case 3 needs the concurrent key claim before the lock tickets; owner asked for smaller reviewable tickets and chose an early layering guard (review findings 20 and 21).

## D-0033 · decision · 2026-11-14 23:35

- **Stage:** 3
- **Title:** Class alignment per ticket run, enforced by the driver
- **Decision:** Ticket runs follow docs/agents/class-alignment.md: a 'Class alignment' issue comment before coding (sources opened or not, pattern, application, adaptation) and a 'Class alignment #N' journal entry after /code-review. scripts/run-tickets.sh fails a ticket missing either. A pre-flight checks the 33 cited sources against docs/agents/course-sources.sha256 and only warns. A source that cannot be opened is noted and never blocks. Adapted from Assignment 2's checklist; delegate handoff, locator re-audit, skill hashing and the fingerprint helper were dropped.
- **Reason:** Unattended overnight runs need a check the agent cannot skip; owner ruled that a missing class source must never stop work, and that nothing may bypass any /implement step.

## D-0034 · decision · 2026-11-14 23:35

- **Stage:** 3
- **Title:** Ticket set trimmed to 19 for token and time
- **Decision:** Merged skeleton with Compose/README and token verification with portfolio read; the layering test stays its own early ticket per D-0032. model:sonnet with stated reasons on the layering test, restart run, Swagger UI and DoD script. The test fixture clones a migrated template database. Ticket runs no longer read the whole stage plan; AGENTS.md test command is python3 -m pytest. Every ticket keeps /code-review.
- **Reason:** Fewer fixed per-run costs without dropping any graded check; owner approved the merges and Sonnet labels and kept full review on every ticket.

## D-0035 · decision · 2026-11-14 23:58

- **Stage:** 4
- **Title:** Codex sequential fallback runbook
- **Decision:** Codex follows docs/agents/codex-fallback.md, claims with owner:codex and 'claimed by codex', and pushes to main after a green suite
- **Reason:** The original handoff packet was lost from /private/tmp; Codex must be able to continue implement steps if Claude's usage runs out

## D-0036 · decision · 2026-11-14 23:59

- **Stage:** 3
- **Title:** Stage 3 tickets published as #2 to #20
- **Decision:** Published the 19 drafts as sub-issues of #1 labelled ready-for-agent, with native blocking edges; #4, #18, #19 and #20 also carry model:sonnet. #2 is the only unblocked ticket.
- **Reason:** Owner approved publishing after the headless permission check; numbering matched file nn to issue #(nn+1) with no gaps.

## I-0007 · issue · 2026-11-15 00:05

- **Stage:** 4
- **Title:** Handoff test: Codex default sandbox has no network
- **Body:** Found by a read-only codex exec smoke test in the clone: with the default workspace-write sandbox, gh issue list exits 1 and git ls-remote exits 128 (cannot resolve github.com). With -c sandbox_workspace_write.network_access=true, gh auth, issue list, ls-remote and pytest (32 passed) all work. Fixed: runbook section 0 gives the launch command, on gpt-6-astra at high effort (the global Codex config is medium).

## I-0008 · issue · 2026-11-15 00:05

- **Stage:** 4
- **Title:** Handoff test: parked driver branches invisible to Codex
- **Body:** park_attempt in scripts/run-tickets.sh keeps interrupted/N and failed/N as local branches in the main checkout and never pushes them, so the Codex clone cannot see them. Fixed: runbook activate step 4 fetches them from the main checkout path (verified in a sandbox clone).

## I-0009 · issue · 2026-11-15 00:05

- **Stage:** 4
- **Title:** Handoff test: Codex status line went to an unseen file
- **Body:** The runbook told Codex to append to _internal/docs/driver-status.md, which is gitignored and local to the clone, so the Claude driver never sees it. Fixed: the runbook drops that step; the closed issue and git log are the record.

## I-0010 · issue · 2026-11-15 00:05

- **Stage:** 4
- **Title:** Handoff test: scheduled resume can overlap Codex or a live driver
- **Body:** clearfolio-resume-driver stands down only if a run-tickets.sh or claude -p process is running or an open issue has owner:codex. Between Codex tickets, or between tickets of a live driver session, neither holds, so the resume could start a second agent on main. Mitigated: the runbook now makes disabling the task mandatory before Codex claims anything. Owner must also disable it if the driver session is still running at 3:11.

## I-0011 · issue · 2026-11-15 00:05

- **Stage:** 4
- **Title:** Driver: usage limit with exit 0 is treated as a failure
- **Body:** Open, to fix. Sandbox run of scripts/run-tickets.sh with a stub claude that prints 'usage limit reached' and exits 0: the ticket goes to failed/N and ready-for-human (exit 10) instead of interrupted/N (exit 30), because the limit grep only runs when the exit status is nonzero. The driver session keeps going after exit 10, so a limit like this would flip every remaining ticket to ready-for-human. Fix: run the limit grep on the log whenever the run made no commit, whatever the exit status.

## I-0012 · issue · 2026-11-15 00:05

- **Stage:** 4
- **Title:** Driver: rerun after a usage limit ignores interrupted/N
- **Body:** Open, to fix. After exit 30 the ticket returns to ready-for-agent and the next --next run starts it fresh: the prompt mentions failed/N only in --retry mode, never interrupted/N, so the parked work is redone and the branch lingers. Fix: when interrupted/N exists, add a line to the /implement prompt telling the agent to read that branch first.

## I-0013 · issue · 2026-11-15 00:08

- **Stage:** 4
- **Title:** Fixed I-0011 and I-0012 in the driver
- **Body:** Fixed in 7c8f228. run-tickets.sh parks the attempt on interrupted/N (exit 30) when the log shows a usage limit and the run either exited nonzero or made no commit, and adds an interrupted/N note to the /implement prompt when that branch exists. tests/test_run_tickets.py covers pass, both limit cases, plain failure and both prompt cases with stub gh and claude.

## X-0001 · ai-correction · 2026-11-15 00:25

- **Stage:** 4
- **Ticket:** #2
- **Produced:** Scenario schema with if READY then results, but no else branch
- **Fault:** A FAILED, QUEUED or RUNNING scenario could carry current/proposed results and still validate
- **Fix SHA:** 1b7f80a
- **Found by:** review-agent

## X-0002 · ai-correction · 2026-11-15 00:25

- **Stage:** 4
- **Ticket:** #2
- **Produced:** Idempotency-Key header schema with pattern ^[A-Za-z0-9_-]{1,128}$ and no matching rule
- **Fault:** jsonschema uses re.search, where $ matches before a trailing newline, so 'abc\n' validates; the pattern text is fixed by D-0031
- **Fix SHA:** 1b7f80a
- **Found by:** review-agent

## D-0037 · decision · 2026-11-15 00:25

- **Stage:** 4
- **Title:** Class alignment #2
- **Decision:** Matches the pattern: one OpenAPI 3.1 file (contracts/clearfolio-openapi.yaml) with components/schemas and $ref, errors in the contract, and tests/contract.py schema_for(method, path, status) carrying components and validating with Draft202012Validator, as in listing 2.3. Departures: the helper also follows $ref into components/responses; per-status error responses narrow the shared Error code enum with allOf; OpenAPI validity is checked by structural tests plus check_schema rather than openapi-spec-validator.
- **Reason:** Bearer scheme, 202 + Location, one Error schema with currentVersion only on STALE_PORTFOLIO (accepted design §2, D-0015); key pattern per D-0031; 409 key reuse per ADR-0005; no 405/413/415 per D-0029. openapi-spec-validator pulls in pydantic and ~10 transitive packages, too much for code the owner must explain. The one-off script became a reusable helper; the live sweep is #16.

## X-0003 · ai-correction · 2026-11-15 00:36

- **Stage:** 4
- **Ticket:** #3
- **Produced:** error_response took an unused message parameter and FRAMEWORK_STATUS had a 410 entry no requirement needed
- **Fault:** Speculative generality beyond the ticket
- **Fix SHA:** 81abaa5
- **Found by:** review-agent

## X-0004 · ai-correction · 2026-11-15 00:36

- **Stage:** 4
- **Ticket:** #3
- **Produced:** framework_code folded every other framework status onto a catalog code but only 405, 413 and 415 were tested
- **Fault:** The ticket's any-other-framework-error rule had no test
- **Fix SHA:** 81abaa5
- **Found by:** review-agent

## X-0005 · ai-correction · 2026-11-15 00:36

- **Stage:** 4
- **Ticket:** #3
- **Produced:** clearfolio/routes/request_log.py cited only accepted design section 9
- **Fault:** Course-citation rule: no course chapter or concept named
- **Fix SHA:** 81abaa5
- **Found by:** review-agent

## X-0006 · ai-correction · 2026-11-15 00:36

- **Stage:** 4
- **Ticket:** #3
- **Produced:** The dev token secret scan skipped README and tests; error-body tests validated against an unrelated operation with no explanation
- **Fault:** Incomplete no-secret check and an unclear test
- **Fix SHA:** 81abaa5
- **Found by:** review-agent

## D-0038 · decision · 2026-11-15 00:37

- **Stage:** 4
- **Title:** Request id and production server for #3
- **Decision:** Accept a client X-Request-ID matching [A-Za-z0-9-]{1,64}, otherwise generate one; serve the API with gunicorn, not the Flask dev server
- **Reason:** Reusing an upstream id is what makes it a correlation id, and the pattern blocks header and log injection; gunicorn keeps debug off and avoids port 5000

## D-0039 · decision · 2026-11-15 00:37

- **Stage:** 4
- **Title:** Class alignment #3
- **Decision:** Matches the pattern: create_app is the composition root (Ch. 5 app.py as a factory), /health/live checks nothing external (Ch. 11 app.py 29-50), errors.py owns the code-to-status table (Ch. 5 STATUS), compose.yaml keeps A2's postgres:17, pg_isready, named volume and 127.0.0.1 port. Departures: module-level app became a factory; framework 405/413/415 fold into NOT_FOUND/INVALID_REQUEST; Compose adds an API service waiting on service_healthy with secrets from .env; request logging added from Ch. 10 at minimal scope
- **Reason:** Factory isolates tests and reads config from the environment; the 405/413/415 fold is D-0029; the API service and env secrets are ticket requirements; logging scope is accepted design section 9

## D-0040 · decision · 2026-11-15 00:40

- **Stage:** 4
- **Title:** Class alignment #4
- **Decision:** Matches the Ch. 5 listing 5.4 pattern (routes only translate, no data-layer import); enforced by an AST test plus planted-violation self-test over direct, aliased and relative imports. Review found no defects (inline review, no sub-agents).
- **Reason:** Course states the rule only; mechanical enforcement is accepted design section 1. Forbidden names (postgres*, psycopg*, clearfolio.db, clearfolio.data) are a guess at the data-layer module name until it exists.

## X-0007 · ai-correction · 2026-11-15 00:47

- **Stage:** 4
- **Ticket:** #5
- **Produced:** db_template always dropped and recreated clearfolio_test_template
- **Fault:** two pytest sessions on the same Compose instance would drop each other's template mid-run
- **Fix SHA:** 629b66c
- **Found by:** review-agent

## X-0008 · ai-correction · 2026-11-15 00:47

- **Stage:** 4
- **Ticket:** #5
- **Produced:** fixture failure message gave only the exception class name
- **Fault:** wrong password or missing role got the same 'not reachable' text with no cause; now the driver's reason is included
- **Fix SHA:** 629b66c
- **Found by:** review-agent

## X-0009 · ai-correction · 2026-11-15 00:47

- **Stage:** 4
- **Ticket:** #5
- **Produced:** constraint tests covered the five listed rejections only
- **Fault:** no test showed a composite foreign key rejecting a cross-group row; added a scenario-in-another-group case
- **Fix SHA:** 629b66c
- **Found by:** review-agent

## X-0010 · ai-correction · 2026-11-15 00:47

- **Stage:** 4
- **Ticket:** #5
- **Produced:** _create and _drop both built the DROP DATABASE statement; helper named _disposable
- **Fault:** duplicated SQL and a name that did not say it creates a database; now one _drop helper and _create_disposable_db
- **Fix SHA:** 629b66c
- **Found by:** review-agent

## D-0041 · decision · 2026-11-15 00:47

- **Stage:** 4
- **Title:** Class alignment #5
- **Decision:** Matches Ch. 6 listing 6.5: numbered NNN_name.sql steps applied in version order and recorded in schema_migrations, skipped once applied; child rows keep their own ids (001_initial.sql). Departures: PostgreSQL advisory lock and per-step transaction (clearfolio/db/migrate.py), composite group-consistent foreign keys and UNIQUE(proposal_id) on ledger_transactions (001_core.sql), migrations run per gunicorn worker via clearfolio/wsgi.py, and tests clone a migrated template database (tests/dbfixtures.py).
- **Reason:** Advisory lock and per-step transaction come from Assignment 2's migrate.py so concurrent starters apply each step once; UNIQUE(proposal_id) is the milestone backstop (D-0022); the template clone is a test-speed choice, not a course pattern. Unreachable PostgreSQL is reported by pytest as a fixture error (exit 1, never a skip), accepted as meeting the fail-not-skip criterion.

## I-0014 · issue · 2026-11-15 00:50

- **Stage:** 4
- **Title:** Compose database port already allocated
- **Body:** docker compose up -d --wait db failed: Bind for 127.0.0.1:5432 failed: port is already allocated. Use this clone on DB_PORT=55432 and allow the test database URL to be configured without touching the other checkout or its containers.
- **Ticket:** #6

## I-0015 · issue · 2026-11-15 00:53

- **Stage:** 4
- **Title:** Docker build metadata blocked by sandbox
- **Body:** Clean Compose startup failed before building: failed to update builder last activity time under Docker buildx activity (operation not permitted). The Compose build requires Docker metadata access outside the repository sandbox.
- **Ticket:** #6

## I-0016 · issue · 2026-11-15 00:54

- **Stage:** 4
- **Title:** Review command unavailable in sandbox
- **Body:** Requested codex exec review --base 758de516f9a1d626c36efec71a049d3b3ed32c78 -m gpt-6.1-sol -c model_reasoning_effort=high exited 1: failed to initialize in-process app-server client: Operation not permitted (os error 1). Proceed with the acceptance-criterion and AGENTS.md self-review alone, as authorized by the owner.
- **Ticket:** #6

## I-0017 · issue · 2026-11-15 00:54

- **Stage:** 4
- **Title:** Git index writes blocked by sandbox
- **Body:** git add and git commit could not create .git/index.lock: Operation not permitted. Git metadata requires approved execution outside the restricted filesystem sandbox.
- **Ticket:** #6

## I-0018 · issue · 2026-11-15 00:55

- **Stage:** 4
- **Title:** Review subprocess cannot access database or local sockets
- **Body:** The requested review command starts with approved access, but its nested sandboxed python3 -m pytest reported 2 failed, 128 passed, 25 errors: PostgreSQL connection at 127.0.0.1:5432 and socket bind failed with Operation not permitted. This is the review subprocess environment; the parent full-suite run using this clone on port 55432 passed all 155 tests.
- **Ticket:** #6

## X-0011 · ai-correction · 2026-11-15 00:56

- **Stage:** 4
- **Ticket:** #6
- **Produced:** The first-start seed test called GET /health/ready but asserted only its HTTP status.
- **Fault:** Self-review found that this HTTP-seam response also needs validation through the existing OpenAPI helper, as required by the contract-first testing convention.
- **Fix SHA:** bae09cb
- **Found by:** review-agent

## D-0042 · decision · 2026-11-15 00:56

- **Stage:** 4
- **Title:** Class alignment #6
- **Decision:** Matches Assignment 2 seed_fresh: advisory-locked, transactional first-start inserts with a populated-data guard. clearfolio/db/seed.py extends the guard to reject partial identities, memberships and portfolios while preserving changed portfolio versions. Startup migrates, seeds, then serves. Readiness follows chapter11/app.py:29-50 through route, service and repository, checking database access and migration versions 1 and 2. Both acceptance-criterion and AGENTS.md self-review and the requested fixed-base review completed; the external review reported no actionable defects and the self-review HTTP contract-validation gap was fixed separately.
- **Reason:** Accepted design sections 4 and 6 and D-0023 deliberately require partial-state refusal, group 1 CAD100 plus one A at version 0, and database-plus-migrations readiness. Shared portfolio locks keep initial-state validation consistent with trading. Test URL configuration isolates this clone on port 55432 because port 5432 is occupied. Clean Compose startup returned 200 ready and the full parent suite passed 155 tests; the nested review test sandbox could not reach PostgreSQL, recorded as I-0018.

## I-0019 · issue · 2026-11-15 00:58

- **Stage:** 4
- **Title:** Compose database port occupied
- **Body:** docker compose up -d --wait db failed: Bind for 127.0.0.1:5432 failed: port is already allocated. Use a local .env override DB_PORT=55432 and run pytest with CLEARFOLIO_TEST_DATABASE_URL pointing to that port; leave other checkouts and containers untouched.
- **Ticket:** #7

## I-0020 · issue · 2026-11-15 00:59

- **Stage:** 4
- **Title:** Host dependency install blocked by sandbox
- **Body:** python3 -m pip install -r requirements.txt could not install PyJWT: Operation not permitted at the host user site-packages directory. Request filesystem approval for the same required host-interpreter installation, with no virtual environment.
- **Ticket:** #7

## I-0021 · issue · 2026-11-15 01:00

- **Stage:** 4
- **Title:** Git index writes require filesystem approval
- **Body:** git add and git commit failed to create .git/index.lock: Operation not permitted. Use approved Git writes in this Codex clone to create the required ticket commits.
- **Ticket:** #7

## I-0022 · issue · 2026-11-15 01:01

- **Stage:** 4
- **Title:** Required review command could not initialize
- **Body:** codex exec review --base 083b1c2e98ca625b34bb0d7be87386516a4dc044 -m gpt-6.1-sol -c model_reasoning_effort=high exited 1: could not create PATH aliases; failed to initialize in-process app-server client: Operation not permitted (os error 1). Per the overnight override, perform the complete acceptance-criterion and AGENTS.md self-review alone.
- **Ticket:** #7

## I-0023 · issue · 2026-11-15 01:02

- **Stage:** 4
- **Title:** Compose build needs Docker configuration write access
- **Body:** docker compose up -d --build --wait failed to update builder last activity time under the Docker buildx activity directory: operation not permitted. Request filesystem approval for the same local Compose build and startup validation.
- **Ticket:** #7

## X-0012 · ai-correction · 2026-11-15 01:03

- **Stage:** 4
- **Ticket:** #7
- **Produced:** The portfolio service imported psycopg solely to classify unavailable-database errors.
- **Fault:** Accepted design section 1 confines database-driver imports to the PostgreSQL adapter. The adapter now exposes DatabaseUnavailable and the service translates it to the protocol-free ServiceUnavailable outcome.
- **Fix SHA:** 9fbca4153c1e782b247ba464216acc4ed6561574
- **Found by:** review-agent

## D-0043 · decision · 2026-11-15 01:03

- **Stage:** 4
- **Title:** Class alignment #7
- **Decision:** Matches chapter8/auth.py pinned verification, chapter8/attacks.py rejection cases and chapter8/app.py edge authentication. Portfolio authorization is checked in the service against current database membership, following chapter8.pdf p7. Full diff self-review against all eleven acceptance criteria and AGENTS.md completed; the storage-driver dependency finding was fixed in 9fbca41 and recorded as X-0012. Required external review could not initialize (I-0022), so the permitted self-review fallback was used.
- **Reason:** ADR-0004 deliberately replaces RS256 with HS256 and an environment secret of at least 32 UTF-8 bytes. Required sub/iss/aud/iat/exp and one-hour CLI lifetime are tested. Database membership replaces token scopes; unknown subjects and outsiders receive 404 (D-0027 B8), and unavailable storage receives shared 503 SERVICE_UNAVAILABLE (D-0030). The data layer uses one read-only snapshot for membership and portfolio rows. All 196 tests passed, including contract-valid 200/401/404/503 outcomes, direct service denial, revocation and no-token logging. Container CLI and real HTTP reads also passed. Port 55432 isolates this clone; containers and local .env are removed under the overnight override.

## I-0024 · issue · 2026-11-15 01:06

- **Stage:** 4
- **Title:** Compose database port occupied
- **Body:** docker compose up -d --wait db failed: Bind for 127.0.0.1:5432 failed: port is already allocated. Use an alternate local port for this clone and pass its URL to pytest; leave the existing listener untouched.
- **Ticket:** #8

## I-0025 · issue · 2026-11-15 01:08

- **Stage:** 4
- **Title:** Review command unavailable
- **Body:** The required codex exec review command failed before reviewing: WARNING: proceeding, even though we could not create PATH aliases: Operation not permitted (os error 1). Error: failed to initialize in-process app-server client: Operation not permitted (os error 1). Follow the owner-authorized fallback: perform the acceptance-criterion and AGENTS.md self-review alone.
- **Ticket:** #8

## I-0026 · issue · 2026-11-15 01:08

- **Stage:** 4
- **Title:** Sandbox blocked Git index writes
- **Body:** git add and git commit failed: Unable to create .git/index.lock: Operation not permitted. Use the tool permission mechanism for the already-authorized ticket commits and push.
- **Ticket:** #8

## D-0044 · decision · 2026-11-15 01:09

- **Stage:** 4
- **Title:** Class alignment #8
- **Decision:** Matches Ch. 5 domain.py Event.reserve: cash/share constraints are centralized in clearfolio/domain.py; immutable trade terms reject invalid quantities and feasibility returns protocol-free outcomes. clearfolio/fixture.py loads 61 aligned dated CAD prices as exact cents, independent of HTTP and persistence. Full diff self-review against all seven acceptance criteria and AGENTS.md found no code defects. The required post-commit external review could not initialize (I-0025), so the permitted self-review fallback was used.
- **Reason:** Seats become cash and shares under accepted-design section 5 (D-0012, D-0019). prices-v1 reproduces the independent A/B oracle and constant CAD10 C series; valuation uses the last aligned date. Tests cover malformed fixtures, exact costs, all required feasibility cases, quantity rejection, pure imports and nonmutating trade application. All 232 tests passed, including 36 new domain/fixture cases. Tests used isolated port 55432 because 5432 was occupied (I-0024); the local .env is removed and this clone is shut down under the overnight override.

## I-0027 · issue · 2026-11-15 01:11

- **Stage:** 4
- **Title:** Compose database port already allocated
- **Body:** docker compose up -d --wait db failed: Bind for 127.0.0.1:5432 failed: port is already allocated. Inspect the existing listener and use an isolated host port for this clone without stopping another project.
- **Ticket:** #9

## I-0028 · issue · 2026-11-15 01:12

- **Stage:** 4
- **Title:** External review cannot initialize
- **Body:** The prescribed codex exec review command exited 1: failed to initialize in-process app-server client: Operation not permitted (os error 1). The permitted full-diff self-review fallback will cover every acceptance criterion and AGENTS.md.
- **Ticket:** #9

## D-0045 · decision · 2026-11-15 01:13

- **Stage:** 4
- **Title:** Class alignment #9
- **Decision:** Matches Chapter 5 section 5.5: clearfolio/risk.py computes each current or proposed view as pure domain code with no Flask or database imports. Valuation-date security and cash weights stay fixed across 60 aligned returns; the mean divides by 60 and sample variance by 59. Full-diff self-review against all six acceptance criteria and AGENTS.md found no defects. The prescribed post-commit external review could not initialize (I-0028), so the authorized self-review fallback was used.
- **Reason:** Proposal section 9 and docs/risk-fixture-oracle.md are the risk authority because the course has no financial example, as accepted-design section 5 specifies. Literal oracle expectations verify both views within absolute 1e-12; tests also cover weights, constant C, cash-only risk, C independence, documented zero-value ValueError and pure imports. Test-first checks failed before implementation. All 240 tests passed, including eight new risk cases, with this clone isolated on port 55432 after I-0027. Cleanup follows the overnight override: remove local .env and this clone containers and volume; leave the other project untouched.

## I-0029 · issue · 2026-11-15 01:15

- **Stage:** 4
- **Title:** Compose database port occupied
- **Body:** docker compose up -d --wait db failed: Bind for 127.0.0.1:5432 failed: port is already allocated. The first proposal regression test reached the existing PostgreSQL using a disposable test database and failed as expected with 404 instead of 201. Use port 55432 for this clone and point the test database URL there; leave the existing port owner untouched.
- **Ticket:** #10

## I-0030 · issue · 2026-11-15 01:17

- **Stage:** 4
- **Title:** Docker builder activity directory is read-only in sandbox
- **Body:** docker compose up -d --build --wait failed before building: failed to update builder last activity time, operation not permitted under the Docker buildx activity directory. Use BUILDX_CONFIG in the writable temporary directory for container verification.
- **Ticket:** #10

## I-0031 · issue · 2026-11-15 01:18

- **Stage:** 4
- **Title:** Requested review command cannot initialize
- **Body:** codex exec review --base 29212c5713b208393babfe6c70acb062f1682131 -m gpt-6.1-sol -c model_reasoning_effort=high exited 1: failed to initialize in-process app-server client: Operation not permitted (os error 1). Per the owner override, perform the acceptance-criterion and AGENTS.md self-review alone.
- **Ticket:** #10

## I-0032 · issue · 2026-11-15 01:18

- **Stage:** 4
- **Title:** Git metadata writes restricted by sandbox
- **Body:** git add and git commit failed before writing: Unable to create .git/index.lock: Operation not permitted. Request tool-level authorization for the explicitly required staging, commit and publish operations in this clone.
- **Ticket:** #10

## D-0046 · decision · 2026-11-15 01:19

- **Stage:** 4
- **Title:** Class alignment #10
- **Decision:** Matches the Chapter 5 service pattern: proposal routes translate HTTP, ProposalService authorizes current membership and orchestrates an injected PostgreSQL repository, and protocol-free exceptions map to the contract error catalog. The OpenAPI request schema drives validation. Full-diff self-review against every acceptance criterion and AGENTS.md found no defects: BUY 1 B and infeasible SELL 5 A persist DRAFT version 0 without changing cash or holdings; malformed terms give 400, unknown securities give 422, reads preserve terms/version with empty scenarios and null latest summary, and authentication and group isolation hold. The prescribed review command also failed after the implementation commit with I-0031, so the authorized self-review fallback applies.
- **Reason:** Accepted design section 1 and D-0027 B6 deliberately adapt EncoreService.reserve to injected persistence and the 400 versus 422 split. Quantities beyond the existing BIGINT storage range are schema-valid but unsupported trades (422), while integral JSON numbers are normalized to whole shares. No feasibility check, scenario implementation or migration change was added. Test-first creation failed with 404 before implementation; all 293 tests now pass, including 53 proposal cases, using this clone database on port 55432. Compose build/start and 20 real HTTP responses passed contract validation. Cleanup follows the overnight override: remove local .env, this clone containers and its volume, leaving the other project untouched.

## I-0033 · issue · 2026-11-15 01:21

- **Stage:** 4
- **Title:** Compose database port already allocated
- **Body:** docker compose up -d --wait db failed: Bind for 127.0.0.1:5432 failed: port is already allocated. Use port 55432 for this clone through its disposable .env and CLEARFOLIO_TEST_DATABASE_URL in the test runner; leave existing containers untouched.
- **Ticket:** #11

## I-0034 · issue · 2026-11-15 01:24

- **Stage:** 4
- **Title:** Sandbox blocked Git writes and initial review startup
- **Body:** Initial git add and git commit failed creating .git/index.lock: Operation not permitted. Authorized Git writes succeeded through the sandbox permission mechanism. Initial codex exec review launch failed to initialize its in-process app-server client: Operation not permitted; run the required post-commit review with the necessary local access.
- **Ticket:** #11

## I-0035 · issue · 2026-11-15 01:26

- **Stage:** 4
- **Title:** Independent review sandbox cannot reach GitHub or PostgreSQL
- **Body:** The post-commit codex review started, but its nested gh issue view failed connecting to api.github.com, and its pytest run failed opening localhost sockets (Operation not permitted on port 5432). It can review the local ticket copy and diff. The outer runner uses this clone database on port 55432 and completed all 326 tests successfully, including the real HTTP oracle test.
- **Ticket:** #11

## X-0013 · ai-correction · 2026-11-15 01:29

- **Stage:** 4
- **Ticket:** #11
- **Produced:** Scenario optional-body detection rejected an empty request with a JSON content type and accepted nonempty chunked payloads without a content type.
- **Fault:** The route inferred body presence from Content-Length or MIME type rather than reading the bounded payload.
- **Fix SHA:** c86f7a07a878d334c0517c9d7e8ebfdef032f1da
- **Found by:** review-agent

## D-0047 · decision · 2026-11-15 01:29

- **Stage:** 4
- **Title:** Class alignment #11
- **Decision:** Matches the inspected Assignment 2 read-only REPEATABLE READ snapshot: authorize, read proposal and portfolio inputs consistently, release the snapshot, check feasibility, then calculate and persist READY inputs and results. The proposal supplies the 202/status URL interaction; Location equals statusUrl. Full-diff self-review against every acceptance criterion and AGENTS.md confirms audit fields, the 60 daily decimal observations, oracle agreement within 1e-12 over real HTTP, 409 precedence including the zero-value SELL and COMMITTED proposal, persisted historical scenarios with created_at/id ordering, and cross-group 404s. Independent review found one optional-body defect; c86f7a0 fixes it with regression tests, recorded separately.
- **Reason:** ADR-0002 deliberately computes synchronously behind the asynchronous contract; ADR-0006 preserves historical results and allows refreshed analysis of the current version. Routes remain HTTP translators and use the injected service/repository with the existing pure trade and risk functions. No schema, dependency, acceptance criterion or blocking edge changed. The final full suite passes all 329 tests through python3 -m pytest using this clone database on port 55432, including 36 scenario cases. Review sandbox network failures are logged separately. Per the overnight override, docker compose down -v removed this clone container, volume and network, and git clean removed .env; the pre-existing project container was left untouched.

## I-0036 · issue · 2026-11-15 01:30

- **Stage:** 4
- **Title:** Compose configuration needs .env
- **Body:** docker compose ps failed because required CLEARFOLIO settings were absent. Create the ignored .env from .env.example for the test database; remove it before committing and stop Compose at completion.
- **Ticket:** #12

## I-0037 · issue · 2026-11-15 01:30

- **Stage:** 4
- **Title:** Compose PostgreSQL port already allocated
- **Body:** docker compose up -d --wait db failed: Bind for 127.0.0.1:5432 failed: port is already allocated. Use port 55432 for this clone via ignored .env and CLEARFOLIO_TEST_DATABASE_URL in the test process; leave the existing listener untouched.
- **Ticket:** #12

## I-0038 · issue · 2026-11-15 01:36

- **Stage:** 4
- **Title:** Sandbox blocked Git index and review runtime
- **Body:** git add and git commit could not create .git/index.lock (Operation not permitted); the prescribed codex exec review could not initialize its in-process app-server client (Operation not permitted). Request the filesystem access needed for the authorized commit and independent review. The full suite passed 384 tests on this clone database at port 55432.
- **Ticket:** #12

## I-0039 · issue · 2026-11-15 01:37

- **Stage:** 4
- **Title:** Independent review sandbox could not run database tests
- **Body:** The prescribed review process started after the implementation commit but its python3 -m pytest run reported 5 failed, 241 passed and 138 errors because PostgreSQL at 127.0.0.1:5432 was unreachable in its sandbox; its environment lacked the host test database override. The host full suite already passed 384 tests with CLEARFOLIO_TEST_DATABASE_URL pointing to this clone at port 55432. Retain the static independent review and use host validation as the test evidence.
- **Ticket:** #12

## D-0048 · decision · 2026-11-15 01:38

- **Stage:** 4
- **Title:** Class alignment #12
- **Decision:** Matches EncoreService.reserve orchestration and Assignment 2 unit_of_work: current membership and approver authorization in the service, pure domain feasibility, and ledger, cash, holdings, proposal state and version written atomically. Explicit READ COMMITTED is set before command queries. Full-diff self-review against every ticket acceptance criterion and AGENTS.md confirms the BUY 8 C result, unchanged draft terms/version, complete ledger row, 401/403/404 precedence, key/schema validation, all seven ordered 409 outcomes, older READY scenario acceptance, refresh and reapproval, committed-proposal analysis rejection, and rollback after all writes. The prescribed gpt-6.1-sol high-effort independent review completed with no actionable defects; self-review also found none.
- **Reason:** ADR-0004 deliberately uses current database roles; accepted design section 2 supplies check order; ADR-0006 permits refreshed analysis and any qualifying READY scenario. Key storage, row locks and race safety remain deferred to #14 and #15 as required. No schema, dependency, acceptance criterion, blocking edge or unrelated label changed. The host python3 -m pytest run passed all 384 tests, including 55 new commit cases, using this clone database on port 55432; review sandbox test limitations are logged separately. Per the overnight override, docker compose down -v removed this clone container, volume and network, and git clean removed .env before commits. The pre-existing project container was left untouched.

## I-0040 · issue · 2026-11-15 01:40

- **Stage:** 4
- **Title:** Compose requires local environment
- **Body:** docker compose ps failed during interpolation because .env was absent. Created it from .env.example as authorized for this run; it will be removed after Docker cleanup.
- **Ticket:** #13

## I-0041 · issue · 2026-11-15 01:40

- **Stage:** 4
- **Title:** Compose PostgreSQL port conflict
- **Body:** docker compose up -d --wait db failed because 127.0.0.1:5432 is already allocated. Use an isolated Compose database on another host port and pass CLEARFOLIO_TEST_DATABASE_URL inside test-launch scripts; do not stop or modify the existing instance.
- **Ticket:** #13

## I-0042 · issue · 2026-11-15 01:42

- **Stage:** 4
- **Title:** Compose build metadata permission
- **Body:** docker compose up -d --build --wait could not write Docker buildx activity metadata outside the workspace. The database-only container is healthy on port 55432. Validate the test-only host HTTP service there and initialize this clone demo database separately through the existing migration and seed functions.
- **Ticket:** #13

## I-0043 · issue · 2026-11-15 01:44

- **Stage:** 4
- **Title:** Review command unavailable
- **Body:** The required codex exec review --base 73418985e787d0cbc1e02606a6227201733c2d06 -m gpt-6.1-sol -c model_reasoning_effort=high exited 1: failed to initialize in-process app-server client: Operation not permitted (os error 1). Per the owner override, perform the acceptance-criterion and AGENTS.md self-review alone.
- **Ticket:** #13

## X-0014 · ai-correction · 2026-11-15 01:46

- **Stage:** 4
- **Ticket:** #13
- **Produced:** The demo-preservation test compared the ambient demo database, which could be empty in the documented database-only test setup.
- **Fault:** A passing empty snapshot did not exercise preservation of actual seed rows. Self-review added an independently seeded disposable demo stand-in and explicit before/after checks for users, memberships, portfolios and holdings.
- **Fix SHA:** fe51a4bece77d1f22859a13b4729fd8c929779ce
- **Found by:** review-agent

## I-0044 · issue · 2026-11-15 01:46

- **Stage:** 4
- **Title:** Independent review sandbox database access
- **Body:** After the implementation commit, the required gpt-6.1-sol high-effort review ran successfully through the approved execution path and reported no actionable defects. Its database-backed tests could not connect to PostgreSQL because its nested sandbox denied sockets; 33 non-database checks passed. The host full suite passed 390 tests on this clone database at port 55432; host race checks also passed after the populated-demo test correction.
- **Ticket:** #13

## D-0049 · decision · 2026-11-15 01:47

- **Stage:** 4
- **Title:** Class alignment #13
- **Decision:** Matches the inspected Chapter 7 reserve_unsafe load-check-save and race runner patterns: two real HTTP approvers execute READY-at-v0 BUY 8 C proposals on a freshly migrated disposable database. A test-only adapter injected through the composition root waits after service checks and before ledger identifier allocation, then saves stale absolute cash, holdings and version. Full-diff self-review against every acceptance criterion and AGENTS.md confirms two 201s, CAD160 ledger spending, CAD20 displayed cash, eight C at version 1, negative CAD60 ledger-implied cash, explicit bounded barrier failure, production-default adapter isolation, seeded demo-row preservation, standalone command and pytest coverage. The independent gpt-6.1-sol high-effort review found no actionable defects. One self-review test-coverage finding was fixed in fe51a4b and recorded separately.
- **Reason:** docs/concurrency-evidence.md deliberately adapts seats and worker delays to cash overspending, a deterministic post-read barrier and ledger reconciliation; ADR-0003 keeps the production constraints and later lock/version protocol. Domain checks stay in the existing service and domain layers; routes are unchanged. Protected cases remain outside this ticket. No schema, dependency, acceptance criterion or blocking edge changed. The final host python3 -m pytest run passed all 390 tests using this clone isolated PostgreSQL instance on port 55432. The standalone command reproduced the oversell while real initialized demo rows stayed unchanged. docker compose down -v removed this clone container, volume and network; git clean removed .env. The pre-existing project container was left untouched.

## I-0045 · issue · 2026-11-15 01:49

- **Stage:** 4
- **Title:** Compose database port occupied
- **Body:** docker compose up -d --wait db failed: Bind for 127.0.0.1:5432 failed: port is already allocated. Use this clone on local port 55432 and set CLEARFOLIO_TEST_DATABASE_URL for validation; leave the existing listener untouched.
- **Ticket:** #14

## I-0046 · issue · 2026-11-15 01:54

- **Stage:** 4
- **Title:** Requested review command unavailable
- **Body:** The requested codex exec review command exited 1: failed to initialize in-process app-server client: Operation not permitted (os error 1). Following the owner override, use the acceptance-criterion and AGENTS.md self-review alone.
- **Ticket:** #14

## I-0047 · issue · 2026-11-15 01:54

- **Stage:** 4
- **Title:** Git metadata requires sandbox authorization
- **Body:** git add and git commit initially exited 128 because .git/index.lock creation was not permitted by the workspace sandbox. Staging succeeded through the authorized Git metadata permission; continue the ticket in this clone.
- **Ticket:** #14

## D-0050 · decision · 2026-11-15 01:56

- **Stage:** 4
- **Title:** Class alignment #14
- **Decision:** Matches the inspected Chapter 3 raw-byte request hashing and stored success/error replay, Chapter 5 service orchestration, and Assignment 2 unique INSERT claim inside the command unit of work. The claim blocks concurrent requests until commit or rollback; READ COMMITTED then reads the saved outcome. Full-diff self-review against every acceptance criterion and AGENTS.md found no actionable defects. The requested post-implementation gpt-6.1-sol review command could not initialize its in-process app-server client (Operation not permitted); the owner-authorized self-review fallback was used, with the environment failure recorded separately.
- **Reason:** ADR-0005 deliberately scopes keys to groups, includes method and proposal path in identity, uses 409 for reuse, retains outcomes for the database lifetime and checks current database authorization before replay. Services return plain values or coded failures; SQL and persisted status translation stay in the data layer, and HTTP rendering stays in routes. Added regression coverage proves byte-for-byte success replay from another app, stale and other business-error replay after state repair, raw-byte/body/path reuse rejection, group isolation, 400/401/403/404/500 rollback, revoked-role denial and colleague replay, new-key resolved-proposal conflicts, concurrent HTTP replay and claimant rollback. The final host python3 -m pytest run passed all 410 tests on this clone isolated PostgreSQL instance at port 55432, including the unsafe control. No schema, dependency, acceptance criterion, blocking edge or unrelated label changed. docker compose down -v removed this clone container, volume and network; git clean removed .env. The existing listener outside this clone was left untouched.

## I-0048 · issue · 2026-11-15 01:58

- **Stage:** 4
- **Title:** Compose PostgreSQL port occupied
- **Body:** docker compose up -d --wait db failed: Bind for 127.0.0.1:5432 failed: port is already allocated. Keep the existing listener untouched; use port 55432 for this clone and CLEARFOLIO_TEST_DATABASE_URL for its tests.
- **Ticket:** #15

## I-0049 · issue · 2026-11-15 02:01

- **Stage:** 4
- **Title:** Sandbox blocks Git index writes
- **Body:** git add and git commit failed with Unable to create .git/index.lock: Operation not permitted because repository metadata is read-only in the sandbox. Use the authorized Git commands with sandbox permission for this clone only.
- **Ticket:** #15

## I-0050 · issue · 2026-11-15 02:02

- **Stage:** 4
- **Title:** Independent review command unavailable
- **Body:** Requested codex exec review --base 5d27cba6a70386d77bf54ceeb7e28522aa7d310a -m gpt-6.1-sol -c model_reasoning_effort=high exited 1: WARNING proceeding, even though we could not create PATH aliases: Operation not permitted (os error 1); Error: failed to initialize in-process app-server client: Operation not permitted (os error 1). Per the ticket-run override, continue with the full self-review alone; do not retry the review command.
- **Ticket:** #15

## D-0051 · decision · 2026-11-15 02:03

- **Stage:** 4
- **Title:** Class alignment #15
- **Decision:** Matches the inspected Chapter 7 pessimistic transaction: the PostgreSQL portfolio FOR UPDATE lock precedes reloading proposal state and checking expectedVersion, and stays held through ledger, portfolio, proposal and idempotency writes. The Assignment 2 whole-command retry pattern is applied with a fresh session, authorization, key claim and reads on each attempt. The full-diff self-review against every acceptance criterion and AGENTS.md found no actionable defects. The requested independent review command could not initialize its app-server client; the owner-authorized self-review fallback was used and the failure recorded as I-0050.
- **Reason:** ADR-0003 combines lock serialization with rejection of obsolete approval; D-0026 narrows retry to SQLSTATE 40P01 and three total attempts, while D-0030 returns 503 with the key unbound after exhaustion. All three protected HTTP cases use the production adapter and fresh disposable CAD100/v0 state, validate the exact response multiset and stored key outcomes, proposal state, CAD20/eight C/v1 and one fully reconciled ledger trade. The same-key case sends identical raw bytes and compares both bodies and transaction IDs. The harness prints every response and final state, fails nonzero on unsafe or protected expectation failures, and preserves demo rows. Real lock-wait tests prove decisions are reloaded under the lock. Injected aborts prove retry after one or two deadlocks, exhaustion after three, atomic rollback and subsequent same-key success; 40001, connection and constraint errors are not retried. The unsafe control remains valid. The full host python3 -m pytest run passed all 422 tests using this clone isolated PostgreSQL port 55432. No schema, dependency, contract, acceptance criterion, blocking edge or unrelated label changed; routes still import no data layer and the unsafe adapter remains test-only.

## I-0051 · issue · 2026-11-15 02:05

- **Stage:** 4
- **Title:** Compose PostgreSQL port already allocated
- **Body:** docker compose up -d --wait db failed: Bind for 127.0.0.1:5432 failed: port is already allocated. Inspecting the existing listener before selecting an isolated test database port; no other checkout will be changed.
- **Ticket:** #16

## D-0052 · decision · 2026-11-15 02:08

- **Stage:** 4
- **Title:** Commit 422 conformance #16
- **Decision:** Keep the published commit 422 INVALID_TRADE response reachable: reject schema-valid scenarioId and expectedVersion values beyond PostgreSQL BIGINT before binding an idempotency key. The HTTP harness found this declared pair had no producing service path; both fields now have regression coverage and the contract description states the boundary.
- **Reason:** Small contract mismatch fix required by #16. Applies accepted-design section 2 commit request-validation precedence (400/422) and the existing draft quantity storage-range rule; no operation, status, acceptance criterion or blocking edge is changed.

## I-0052 · issue · 2026-11-15 02:09

- **Stage:** 4
- **Title:** Review command unavailable
- **Body:** The prescribed codex exec review --base 5bc5ea08157765403d28cfa63361fb645cf19bd0 -m gpt-6.1-sol -c model_reasoning_effort=high exited 1: WARNING: proceeding, even though we could not create PATH aliases: Operation not permitted (os error 1); Error: failed to initialize in-process app-server client: Operation not permitted (os error 1). Following the owner override: do the complete acceptance-criterion and AGENTS.md self-review alone; do not retry or escalate the review command.
- **Ticket:** #16

## X-0015 · ai-correction · 2026-11-15 02:10

- **Stage:** 4
- **Ticket:** #16
- **Produced:** The new commit 422 range guard used a signed 64-bit maximum for both scenarioId and expectedVersion, and the contract description called both limits 64-bit.
- **Fault:** Self-review against migrations found scenarios.id is BIGSERIAL but portfolios.version is INTEGER. The original tests used 2**63 for both fields and missed the actual 32-bit version boundary.
- **Fix SHA:** 2d83cfbcc30cd1b7c3111106dbb56166956279ca
- **Found by:** review-agent

## D-0053 · decision · 2026-11-15 02:12

- **Stage:** 4
- **Title:** Class alignment #16
- **Decision:** Matches Chapter 2 listing 2.3 and Assignment 2 conformance: reuse schema_for/validate_response with jsonschema, start the #13 production live process against a migrated and seeded disposable database, and drive all service behavior over HTTP without importing handlers. The full-diff self-review against every acceptance criterion and AGENTS.md is complete. One finding, the INTEGER version boundary, was fixed separately in 2d83cfb and recorded as X-0015. The prescribed independent review could not initialize its app-server client (I-0052); the owner-authorized self-review fallback was used.
- **Reason:** The ticket deliberately extends the course sample to all 41 contract operation/status pairs: 28 validate live and 13 explicit 500/503 exemptions report covered in-process by #3, #6, #7 and #15. New statuses and operations, including future 500s, fail coverage accounting. HTTP status or schema mismatches fail the command and do not count as coverage. One documented command runs under pytest with dod5; headers record command, revision/dirty state and versions. D-0052 describes the small missing-422 service fix, with BIGINT scenario IDs and INTEGER versions checked after authorization and before key claim; boundary tests prove representable values reach business checks and rejected values leave the key unbound. The final host python3 -m pytest run passed all 430 tests using this clone isolated PostgreSQL port 55432 after the recorded port conflict I-0051. No dependency, route, acceptance criterion, blocking edge or unrelated label changed; no service fault-injection option was added. The existing database container and the other checkout were left untouched.

## I-0053 · issue · 2026-11-15 02:13

- **Stage:** 4
- **Title:** Compose requires local environment file
- **Body:** docker compose ps -a failed before startup because CLEARFOLIO_DATABASE_URL and token settings were unset. Create the ignored .env from .env.example for this run and remove it before committing.
- **Ticket:** #17

## I-0054 · issue · 2026-11-15 02:13

- **Stage:** 4
- **Title:** Default PostgreSQL port occupied
- **Body:** docker compose up -d --wait db failed: Bind for 127.0.0.1:5432 failed: port is already allocated. Leave the existing listener alone; use DB_PORT=55432 in the temporary .env and pass CLEARFOLIO_TEST_DATABASE_URL for this isolated Compose database to the host test subprocess.
- **Ticket:** #17

## I-0055 · issue · 2026-11-15 02:16

- **Stage:** 4
- **Title:** Review command unavailable
- **Body:** The requested codex exec review --base f47130f0f8ca8107784418c0781554265e2c47a5 -m gpt-6.1-sol -c model_reasoning_effort=high could not initialize: Operation not permitted (os error 1), failed to initialize in-process app-server client. Per the ticket-run override, complete the acceptance-criteria and AGENTS.md self-review alone.
- **Ticket:** #17

## D-0054 · decision · 2026-11-15 02:17

- **Stage:** 4
- **Title:** Class alignment #17
- **Decision:** Matches Chapter 3 section 3.6: hostile and malformed requests use stable catalog codes and generic JSON envelopes. Chapter 8 section 8.4 supplies the untrusted-input verification principle; the cited notes pages were opened before coding. The full diff was self-reviewed against every acceptance criterion and AGENTS.md after the implementation commit. No review findings required a correction commit; the independent review command was unavailable (I-0055), so the authorized self-review fallback was used.
- **Reason:** No course hostile-input test example applies. Per D-0029, malformed bodies and oversized or wrong-content-type bodies return 400 INVALID_REQUEST, while invalid path IDs and unsupported methods return 404 NOT_FOUND. The new group-operation tests validate the contract, exact sanitized messages, SQL-like and Unicode data, long strings, negative and huge malformed numbers, null bodies and unchanged application rows after rejected writes. Existing schema-valid trade overflow remains the contract-defined 422. Test-first reproduction showed deeply nested JSON returned 500 on all three POST operations; the HTTP parsing helper now translates only decoder RecursionError to INVALID_REQUEST. Compose already disables debug; its dod8 test now requires the explicit value. All 515 tests passed via python3 -m pytest against this clone isolated PostgreSQL on port 55432; no dependencies, acceptance criteria, blocking edges or unrelated labels changed.

## I-0056 · issue · 2026-11-15 02:19

- **Stage:** 4
- **Title:** Compose requires local environment
- **Body:** Initial docker compose ps failed because .env was absent and required API settings could not be interpolated. Create .env from .env.example for validation and remove it before committing.
- **Ticket:** #18

## I-0057 · issue · 2026-11-15 02:20

- **Stage:** 4
- **Title:** Docker buildx activity directory is sandbox restricted
- **Body:** docker compose up -d --build --wait failed: failed to update builder last activity time under the host Docker buildx directory (operation not permitted). Use a temporary BUILDX_CONFIG directory for the build.
- **Ticket:** #18

## I-0058 · issue · 2026-11-15 02:20

- **Stage:** 4
- **Title:** Default PostgreSQL port occupied
- **Body:** docker compose up -d --wait db failed: Bind for 127.0.0.1:5432 failed: port is already allocated. Preserve unrelated containers and use separate local Compose ports plus CLEARFOLIO_TEST_DATABASE_URL for validation.
- **Ticket:** #18

## I-0059 · issue · 2026-11-15 02:22

- **Stage:** 4
- **Title:** Required review command unavailable
- **Body:** codex exec review --base 34836a38bd39daabe9bab4716daab3346048ca73 -m gpt-6.1-sol -c model_reasoning_effort=high exited 1: failed to initialize in-process app-server client: Operation not permitted (os error 1). Proceed with the required acceptance-criterion and AGENTS.md self-review alone, per the owner override.
- **Ticket:** #18

## D-0055 · decision · 2026-11-15 03:16

- **Stage:** 4
- **Title:** Class alignment #18
- **Decision:** Matches the Assignment 2 restart pattern: before/after state printed, disposable database, standalone command. Departures: restarts the db container not the app process; ledger read by SQL since the contract has no ledger GET.
- **Reason:** Ticket #18 specifies the database restart and the six-operation contract exposes no ledger read; review findings on error masking in finally and the test-database override were rejected as edge cases that still exit non-zero.

## X-0016 · ai-correction · 2026-11-15 03:16

- **Ticket:** #18
- **Produced:** Restart harness test asserting the After restart line for every corruption case
- **Fault:** The proposal-corruption case fails while reading, before the after-state prints, so the test failed
- **Fix SHA:** 17cee83
- **Found by:** human

## X-0017 · ai-correction · 2026-11-15 03:20

- **Stage:** 4
- **Ticket:** #19
- **Produced:** Swagger UI page config without validatorUrl
- **Fault:** Swagger UI 4.x requests validator.swagger.io for non-localhost hosts, breaking the no-external-host rule when opened by LAN address
- **Fix SHA:** 1835c0d
- **Found by:** review-agent

## D-0056 · decision · 2026-11-15 03:20

- **Stage:** 4
- **Title:** Class alignment #19
- **Decision:** Matches the Ch. 2 §2.8 pattern: the contract file is served byte for byte and the Swagger UI page loads it, so the contract drives the client. Departures: Swagger UI 4.15.5 assets are vendored from the swagger-ui-bundle wheel, and persistAuthorization is on for the demo. Review findings on test style, route naming and a missing dodN marker were rejected: no DoD item covers the UI.
- **Reason:** No course example serves Swagger UI; assets are vendored for an offline demo and bearer auth comes from the contract (stage plan section 3).

## X-0018 · ai-correction · 2026-11-15 03:25

- **Ticket:** #20
- **Produced:** check_dod.py ended without re-checking /health/ready after the checks, though the ticket requires the stack up and healthy
- **Fault:** check 7 restarts the db container; a failure there could leave the stack unhealthy and the script still reported PASS
- **Fix SHA:** bb7f48c
- **Found by:** review-agent

## D-0057 · decision · 2026-11-15 03:25

- **Stage:** 4
- **Title:** Class alignment #20
- **Decision:** Matches the pattern: no implementation example applies; the script only runs existing pytest markers and harnesses. Review items rejected: executable bit on the wrapper (tests read it, the ticket runs python3), Check dataclass, and --build on compose up (a clean checkout needs a fresh image).
- **Reason:** Ticket scopes the wrapper as read-only checked and adds no test logic; the other smells are judgement calls with no behavioural fault.

## I-0060 · issue · 2026-11-15 10:38

- **Stage:** 5
- **Title:** check_dod.sh not executable
- **Body:** scripts/check_dod.sh was committed without the executable bit, so the stage 5 command scripts/check_dod.sh failed with permission denied. Ran it with sh, then set the bit in git.

## D-0058 · decision · 2026-11-15 10:38

- **Stage:** 5
- **Title:** Stage 5 verification passed
- **Decision:** All ten definition-of-done checks pass from a clean state (docker compose down -v, then scripts/check_dod.sh) at commit 094d51c: race cases, unsafe oversell, idempotent replay, 401/403/404, live conformance, risk oracle, migrations and restart durability, debug off, layering, clean Compose start.
- **Reason:** Stage plan section 5, stage 5 requires a journal entry with the check results and the verified commit SHA.

## X-0019 · ai-correction · 2026-11-15 10:40

- **Stage:** 4
- **Ticket:** #4
- **Produced:** Layering self-test planted only clearfolio.postgres and clearfolio.data, neither of which exists; the real data layer clearfolio.db was in the forbidden list but never exercised
- **Fault:** The #4 run skipped /code-review, so the self-test was not checked against the actual package layout
- **Fix SHA:** 4d0db37
- **Found by:** review-agent

## D-0059 · decision · 2026-11-15 10:40

- **Stage:** 5
- **Title:** Post-hoc review of #4
- **Decision:** Reviewed tests/test_layering.py against #4's criteria: one fix (real clearfolio.db planted cases, mutation-checked). Rejected: importlib.import_module and attribute access via a parent import are not detected; out of scope for an import-statement check and no route does either.
- **Reason:** #4 closed without its code review running.

## I-0061 · issue · 2026-11-15 10:58

- **Title:** Frontend discovery GitHub access required sandbox escalation
- **Body:** During the grill-with-docs frontend discovery, gh issue list could not connect to api.github.com in the default sandbox. Retried the read-only command with sandbox escalation successfully and read spec #1; GitHub access is available for later spec and ticket work.

## D-0060 · decision · 2026-11-15 10:59

- **Stage:** 6
- **Title:** Code walkthrough written
- **Decision:** Added docs/code-walkthrough.md: a commit and a 401/403/404 traced through every layer with file and line references, what the row lock, version check and idempotency record each prevent, three drills (groupName on the portfolio read, approver-only scenario requests, REPEATABLE READ commits) and 30 owner questions. Each drill was run on a scratch copy and its observed failing tests are listed; the authorization drill touches the contract and several shared test helpers.
- **Reason:** Stage plan section 5, stage 6. All 138 path:line references were checked against the code.

## I-0062 · issue · 2026-11-15 10:59

- **Stage:** 6
- **Title:** Isolation drill: REPEATABLE READ aborts instead of returning 409
- **Body:** Changing the commit transaction to REPEATABLE READ fails 14 tests: the lock waiter gets 40001 (reported as 503) instead of STALE_PORTFOLIO or PROPOSAL_ALREADY_COMMITTED, and the unsafe control no longer oversells. Recorded as walkthrough drill 3; no code change, READ COMMITTED stays per ADR-0003.

## D-0061 · decision · 2026-11-15 10:59

- **Stage:** 7
- **Title:** Milestone demo doc and curl fallback
- **Decision:** Added docs/milestone-demo.md (opening deferral sentence, 5-minute talk outline, demo script from clean start to idempotent replay, likely questions from the ADRs and journal, pre-flight list) and scripts/demo_curl.sh. The curl fallback ran end to end on an isolated Compose project (-p cfverify, ports 8011/5443, removed afterwards); tests/run_races.py takes about 3 seconds. The demo starts the stack without --build so it works with Wi-Fi off.
- **Reason:** Stage plan section 5, stage 7. The owner's Wi-Fi-off rehearsal and the milestone tag remain.

## D-0062 · decision · 2026-11-15 10:59

- **Title:** Minimal frontend discovery baseline
- **Decision:** Reviewed the existing service spec, contract, accepted design, ADRs, glossary and implementation for a new frontend grill. Baseline python3 -m pytest passed all 534 tests in 58.99 seconds. No demo data was reset or changed; no frontend scope decision has been accepted yet.
- **Reason:** The new spec must explicitly revise the custom-client deferral, preserve the six-operation contract and stale-approval/idempotency semantics, and require a provisioned browser verification path because browser automation is not configured for the current headless driver.

## D-0063 · decision · 2026-11-15 12:36

- **Title:** Minimal frontend grill round 1
- **Decision:** Owner chose Q1 A: app workflow, authorization failures, commit replay and stale-analysis recovery in the frontend; deterministic concurrency races remain in the existing terminal harness. Q2 A: use the existing six domain operations, remember created/opened proposals locally and allow opening by ID, with no claim to server-wide proposal history. Q3 B: a local launch command automatically prepares demo identities. Q4 A: a clean workspace with portfolio summary, trade form, side-by-side scenario comparison, explicit commit and expandable request/error details.
- **Reason:** Owner answers in the frontend grill. This explicitly revises the prior custom-client deferral; the remaining service, contract, authorization, synchronous-scenario and concurrency decisions stay in force. Token handoff, exact controls and browser-verification details remain open.

## D-0064 · decision · 2026-11-15 12:42

- **Title:** Minimal frontend grill round 2
- **Decision:** Owner accepted Q5 through Q10: same-origin Flask page with plain locally bundled HTML/CSS/JavaScript; explicitly enabled host-loopback demo mode supplying short-lived tokens for seeded identities without exposing the signing secret or bypassing backend authorization; separate persistent demo Compose project with an explicit --fresh reset limited to that project; independent per-tab identity and opened proposal IDs across reloads without persistent token storage; member commit attempts and unauthenticated/outsider profiles exercise real 403/401/404 responses; explicit Commit, exact Retry/replay last commit and Analyze again controls, with fresh review after stale conflicts and outcome-unknown handling after ambiguous commit responses.
- **Reason:** Owner accepted every recommendation in grill round 2. Normal startup remains outside demo mode; automatic HTTP login/minting, silent approval, additional domain operations and resets of the existing project database remain outside the accepted frontend scope.

## D-0065 · decision · 2026-11-15 12:51

- **Title:** Minimal frontend grill visual and verification choices
- **Decision:** Owner accepted Q13: fresh demo defaults to Group 1 member with BUY 1 B prefilled. Q15: Chromium-only browser verification. Owner revised Q12 to tables plus a chart and Q14 to custom ClearFolio branding with one chart option. Q11 remains open pending comparison with GitHub proposal/review workflow; chart type and branding details remain open.
- **Reason:** Owner answers in round 3 of the frontend grill. Research the GitHub workflow against the six-operation API and use ask-matt to identify real installed frontend-verification skills before proposing the remaining decisions.

## D-0066 · decision · 2026-11-15 12:52

- **Title:** Frontend workflow and verification research
- **Decision:** GitHub PR documentation supports proposing one cohesive proposal detail with a saved trade summary, current-versus-proposed comparison, advisory next-action summary, final explicit commit area and receipt; no new backend statuses or separate approval are needed. ask-matt audit found no installed skill that guarantees all frontend controls. The fitting implementation route is implement/tdd at a real Chromium-to-HTTP-to-disposable-PostgreSQL seam, an audit-tests review of behavioral proof, and code-review Standards plus Spec. browser-automation explicitly excludes E2E testing; playwright-pro and webapp-testing are not installed, and senior-qa is a React/Next.js-oriented reference whose generated stubs are not proof.
- **Reason:** Research requested by the owner during Q11 and the ask-matt check. Sources: https://docs.github.com/en/pull-requests/get-started/about-pull-requests and https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches ; local ask-matt, tdd, senior-qa, audit-tests, diagnosing-bugs and code-review skills were inspected. The improved flow, exact chart and branding remain proposals awaiting owner decisions.

## D-0067 · decision · 2026-11-15 12:59

- **Title:** Frontend flow and chart accepted
- **Decision:** Owner accepted revised Q11: one proposal-centered flow with saved trade summary, scenario comparison, advisory next-step summary, explicit commit area and receipt. Owner accepted Q16: one horizontal bar chart comparing current and proposed daily volatility using returned scenario values, a zero baseline and explicit daily-decimal/text labels. Owner delegated Q17 branding research and final palette/identity choice to this session.
- **Reason:** Owner answers after GitHub workflow and ask-matt research. Branding will be chosen from primary-source research and documented for the implementing agent; no further preference question is needed to choose the visual direction.

## D-0068 · decision · 2026-11-15 13:08

- **Title:** ClearFolio brand direction chosen
- **Decision:** Under the owner-delegated Q17 choice, use a paper-and-ink working-sheet identity: Paper #F4F0E6, Surface #FFFDFA, Ink #24271F, Muted #62665B, Pine #304B3C, Copper #A74B30 and decorative Rule #C9C9B9. Use a ClearFolio serif wordmark, Shared Paper Portfolio descriptor, system sans controls and tabular figures, with an optional original offset-folio mark. Current volatility is Pine, Proposed is Copper, both directly labelled as historical daily decimals. Recorded the researched identity and contrast rules in docs/brand-guidelines.md and the consolidated grill outcome/browser-verification contract in docs/frontend-design.md; docs/design/clearfolio-brand-study.html is a static specimen, not app implementation or verification.
- **Reason:** Owner requested researched branding and delegated the final choice. Primary references are Pentagram Coller Capital, Ragged Edge Papier, Linear interface refresh and Notion brand-campaign explanation. WCAG sRGB calculations verify the principal text/button pairs at 4.5:1 or higher; the brand guide cites W3C and ONS rules. No new ADR is needed for this easily reversible visual choice. Final shared-understanding confirmation is pending before the spec/ticket stage.

## I-0063 · issue · 2026-11-15 13:08

- **Title:** Brand study local-file preview blocked
- **Body:** The browser computer-use tool rejected file:/// navigation to the local docs/design/clearfolio-brand-study.html specimen because its URL policy allows only http/https and explicitly forbids workaround attempts. No proxy, alternate browser or indirect preview was attempted. The static study remains saved but visually unverified. Branding research, documented scope and independent contrast calculations were completed without relying on that preview.

## I-0064 · issue · 2026-11-15 13:18

- **Stage:** 6
- **Title:** Documentation validation required sandbox network access
- **Body:** Initial dependency download could not resolve the host in the sandbox; the pinned renderer and its license were downloaded with scoped network access. Local HTTP preview binding was denied, and the in-app browser disallowed file URLs; no browser workaround was attempted. The first full pytest run could not connect to localhost PostgreSQL because sandbox sockets were denied (15 failed, 262 passed, 257 setup errors); rerun with local network access requested.

## D-0069 · decision · 2026-11-15 13:27

- **Stage:** 6
- **Title:** Organize learning documentation editions
- **Decision:** Keep editable walkthrough and demo Markdown in docs/learning with generated offline browser and Word editions, an index, and design notes. Preserve the old documentation paths as entry links. Create the separate local learning-docs-toolkit Git repository at bbfff5f with evidence, patterns, templates, shared reader assets, and export tools; no remote is configured.
- **Reason:** The owner selected a separate local repository and browser, Markdown, and local Word formats. Purpose-first chunks, nearby state and sources, optional detail, resumption cues, and retrieval checks apply the cited guidance while distinguishing ADHD models from general learning research. All 534 tests pass with localhost access; reader DOM checks pass, all 30 questions and exact code blocks survive Word export, both Word accessibility audits have no findings, and all 25 rendered pages were inspected. The in-app browser blocked local HTML preview; visual browser QA remains a limitation.

## D-0070 · decision · 2026-11-15 13:27

- **Stage:** 7
- **Title:** Separate the live demo cue sheet from preparation
- **Decision:** Keep the required operation order and all core commit, race and authorization evidence. Separate online pre-flight, offline rehearsal, the live sequence, recovery and likely questions. Repeat roles, IDs, exact commit body and key at the action; label destructive demo resets. Budget five minutes of talk, seven minutes of demonstration and three minutes of questions as rehearsal targets.
- **Reason:** The previous action estimates left little question time. Explicit state and expected results reduce backtracking during presentation; rehearsal must still confirm the timing. The existing curl fallback is unchanged and starts from a deliberately clean seed; the race command remains unfiltered so failures stay visible.

## D-0071 · decision · 2026-11-15 14:31

- **Stage:** 7
- **Title:** Submission boundary and service-only zip
- **Decision:** Supporting material lives under _internal/ (learning editions in _internal/learning, frontend grill and brand docs in _internal/frontend, course provenance in _internal/course) or stays in place with export-ignore when tools hard-code its path (AGENTS.md, CLAUDE.md, .claude, docs/agents, the journal/driver/alignment scripts and their tests). scripts/package_submission.sh builds dist/clearfolio-submission.zip from HEAD with git archive. Submitted docs no longer show journal ids or internal paths; the ids stay in HTML comments. The docs/code-walkthrough.md and docs/milestone-demo.md entry stubs were removed, superseding D-0069's decision to keep the old paths and its docs/learning location.
- **Reason:** The owner wants to hand in the service without supporting documentation. Moving files to the same folder depth keeps every relative link in the learning editions working; export-ignore avoids path churn in agent tooling the day before the demo. The extracted zip passes python3 -m pytest. No ADR because the boundary is easy to reverse.

## X-0020 · ai-correction · 2026-11-15 14:31

- **Ticket:** #16
- **Produced:** tests/conformance.py print_header ran git rev-parse and git status with check=True
- **Fault:** The live conformance harness crashed outside a git checkout, so three dod5 tests failed in the submission zip
- **Fix SHA:** 3bf420e
- **Found by:** review-agent

## X-0021 · ai-correction · 2026-11-15 14:32

- **Ticket:** #0
- **Produced:** Moved docs/learning to _internal/learning assuming same-depth moves keep every relative link
- **Fault:** Links to sibling docs (../adr/, ../risk-fixture-oracle.md, ../milestone-brief.md, ../concurrency-evidence.md, ../course-references.md) broke in the Markdown and HTML editions; the Word editions use pinned GitHub URLs and were unaffected
- **Fix SHA:** 7fe7037
- **Found by:** review-agent

## D-0072 · decision · 2026-11-15 16:11

- **Title:** Useful return and volatility chart trial
- **Decision:** Owner rejected the repetitive daily-return line and requested useful comparisons over time. Researched and browser-tested a proposed pair: hypothetical growth of index100 and trailing20-observation sample daily volatility, with identical current/proposed dates and underlying prices. The separate first-path seed387 synthetic preview preserves 61 dates and final A100/B100/C10; it leaves production prices-v1, backend and OpenAPI unchanged. Endpoint indices are102.036755/104.125265; full-window daily volatilities0.0101134934/0.0074432226; chart payloads, risk-engine parity, rolling gaps, all four legend toggles, keyboard inspection, descriptions and fixed scales were checked. Findings and proposed fixture/server-history scope are in _internal/frontend/chart-comparison-research.md; chart adoption remains pending.
- **Reason:** Primary sources: PerformanceAnalytics chart.CumReturns, chart.RollingPerformance and Return.portfolio documentation. A richer demo fixture and optional server-computed history through existing scenario GET would make the comparison real while preserving six operations and the thin frontend. The owner must settle that scope change before the spec is finalized.

## I-0065 · issue · 2026-11-15 16:11

- **Title:** Chart preview environment changes and sandbox permissions
- **Body:** During the chart trial, the installed visualize cache alternated between versions1.0.103 and1.0.89, invalidating fixed helper paths and changing the documented chart runtime pin. Resolved the active installed helper and its exact documented pin immediately before offline validation/preview launch; final two-chart validation passed. Default sandbox denied localhost serving and terminating earlier escalated preview processes; explicit sandbox escalation allowed the temporary preview and cleanup. Frontend planning documents had also moved to _internal/frontend during the owner-directed submission cleanup; research was saved there after rereading AGENTS.md. No production data or service configuration was changed.

## D-0073 · decision · 2026-11-15 16:49

- **Title:** Frontend findings consolidated for spec synthesis
- **Decision:** Implemented the owner-approved consolidation plan in _internal/frontend/frontend-design.md: classify accepted decisions, verified facts, superseded choices and required implementation evidence; lock paired growth-of100/rolling20 fixed-weight history, richer prices-demo-v2 and optional server-persisted scenario history while retaining six URLs and original oracle/default; clarify legacy missing history versus invalid responses; add F01-F21 finding-to-story-to-acceptance-to-verification rows. Updated branding guidance, archived the old bar specimen and added glossary terms. Retained raw/promoted fixtures, independent four-allocation oracle, prototype payload and screenshot under _internal/frontend/evidence. Independent checks confirmed hashes, all numerical/window expectations, 12 local links and no consistency defects.
- **Reason:** Owner accepted Historical comparison and Fixed-weight analysis during planning and explicitly requested implementation of the documentation plan. Service/contract code and production fixtures remain unchanged; no GitHub issues were published. Final consolidated readback/test-seam confirmation is pending before to-spec synthesis/publication. Full current application/browser acceptance remains implementation work, separate from numerical and prototype evidence.

## I-0066 · issue · 2026-11-15 16:53

- **Stage:** 6
- **Title:** Local HTML preview blocked during contrast validation
- **Body:** The browser URL policy blocks binding the existing local HTML tab. No alternate browser surface or indirect route was used. DOM-model checks and CSS review passed, but live desktop/narrow layout, 200 percent zoom, text-spacing, grayscale, forced-colour and browser print inspection remain unverified. The limitation and pending reader tasks are recorded in _internal/learning/design-notes.md.

## D-0074 · decision · 2026-11-15 16:53

- **Stage:** 6
- **Title:** Use a shared contrast hierarchy in learning editions
- **Decision:** Use the owner-selected navy section bands, neutral checkpoint bands, labelled blue key ideas, green checks and expected results, and amber consequences in the browser and Word learning editions. Store one palette and label mapping in the separate local learning-docs-toolkit repository and retain Markdown as the source.
- **Reason:** The former body text was already approximately 15.7:1, but section borders were approximately 1.4:1. Toolkit evidence entries E13-E17 distinguish W3C grouping and contrast guidance from limited adult and childhood ADHD research; no reviewed evidence establishes a universal ADHD palette. Four focused export/contrast tests and all three DOM-model document checks pass. All 29 final Word pages were visually reviewed and both structural accessibility audits report no findings. All 30 questions, exact command blocks and demo order remain. Browser visual checks are limited by the local-file policy; personal usefulness awaits reader feedback. Application code was not changed. Changes remain uncommitted and unpublished.

## D-0075 · decision · 2026-11-15 17:02

- **Title:** Frontend spec confirmed and published as #21
- **Decision:** Owner confirmed the consolidated readback and Chromium-to-real-HTTP-to-disposable-PostgreSQL plus independent-math seams. Synthesized and published Spec: ClearFolio demo workspace and historical scenario comparison as https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/21 with ready-for-agent. Its self-contained body includes 68 user stories, accepted historical model/optional persisted-history scope, full reviewed 61-row fixture table, numerical expectations, all21 acceptance areas, explicit Playwright/Chromium setup and existing ten DoD obligations. Published body was read back and matched _internal/frontend/frontend-spec.md; repository target and label verified. No tickets were claimed, service code changed or commits pushed.
- **Reason:** Owner answered Yes to final scope/test-seam confirmation after requesting the approved consolidation and to-spec workflow. The to-spec skill requires synthesis without another interview and publication to the configured GitHub tracker. Subsequent to-tickets and implementation remain separate owner-invoked workflows.

## D-0076 · decision · 2026-11-15 17:29

- **Stage:** 3
- **Title:** Publish frontend implementation tickets #22-#30
- **Decision:** Published nine approved ready-for-agent tickets from spec #21: #22 browser verification; #23 persisted historical scenarios and exact reviewed fixture; #24 isolated launcher, identities and portfolio workspace; #25 proposal drafting/opening; #26 saved scenario review; #27 accessible charts; #28 commit and exact replay; #29 stale-approval recovery; #30 integrated offline/package acceptance. Native blockers: #23 by #22, #24 by #23, #25 by #24, #26 by #25, #27 and #28 by #26, #29 by #28, #30 by #27 and #29. Every ticket carries self-contained acceptance criteria, applicable course locators/adaptations, real Chromium gates and completion/review requirements. The workspace frontend lives in top-level frontend/ with backend Python responsibilities separate and thin same-origin Flask serving/bootstrap. Verified all published bodies, labels and edges, the 61 normative price rows in #23, and unchanged source issue #21.
- **Reason:** The owner approved the nine-slice breakdown and explicitly required a clear frontend/backend distinction. Browser verification comes first; charts and commit can proceed independently after tabular scenario review. Integration acceptance includes offline launch, isolated reset/preservation, credential recovery, immutable history, packaging and the original ten service checks.

## I-0067 · issue · 2026-11-15 17:29

- **Stage:** 3
- **Title:** GitHub source discovery needed network escalation
- **Body:** During ticket-planning source discovery, a sandboxed gh issue list failed with error connecting to api.github.com. Repeating the read with approved network escalation succeeded. All nine approved tickets were subsequently published and independently read back with their expected bodies, labels and native blocking relationships; source issue #21 remained unchanged.
- **Ticket:** #21

## I-0068 · issue · 2026-11-15 17:36

- **Stage:** 3
- **Title:** Preparation checks needed local network and process access
- **Body:** The default sandbox blocked localhost PostgreSQL/HTTP connections during the planning test run and process inventory during preparation. Approved escalation allowed the full suite and the driver-process check to run without changing application configuration or weakening tests. The final preparation run of python3 -m pytest passed all 535 tests in 60.84 seconds, and no run-tickets or headless implementation process was active. This was an environment restriction, not an application failure.

## D-0077 · decision · 2026-11-15 17:36

- **Stage:** 3
- **Title:** Frontend preparation baseline and implementation handoff
- **Decision:** After the owner-approved ticket round, retain frontend planning and all six evidence files under _internal/frontend, learning sources and derived HTML/Word editions under _internal/learning, and the shared glossary at the root. Preparation commits eda5dac and 0d141b3 separate frontend specification/evidence from learning presentation changes; this final journal/handoff commit completes the baseline. Add a dated frontend follow-up to the existing stage plan, recording accepted spec #21, published tickets #22-#30, their native blockers and the top-level frontend runtime boundary. Remove ready-for-agent from open parent spec #21 so the sequential Claude driver starts with unowned, unblocked #22. No ticket is claimed or closed and implementation remains owner-started.
- **Reason:** The owner requested implementation of the three-commit, single-push preparation plan after ticket creation. Read back all nine ticket structures and native blocking edges, confirmed their Part of #21 parent references and required course/browser/completion sections, matched the local spec to unchanged issue #21 and all 61 normative price rows in #23 to the reviewed fixture. Both fixture hashes, local Markdown links, unchanged learning command blocks, DOCX archive integrity and new-private-path checks pass. The full current suite passes 535 tests in 60.84 seconds with localhost access. Existing browser visual limitations remain recorded; the external learning toolkit stays outside the repo. Publish only after a clean tree and fast-forward synchronization check, then verify the committed-HEAD submission boundary.

## D-0078 · decision · 2026-11-15 18:26

- **Stage:** 4
- **Title:** Swagger UI 5.29.0, same-origin server and in-memory authorization (#22)
- **Decision:** Vendor Swagger UI 5.29.0 (from drf-spectacular-sidecar 2025.10.1, Apache-2.0) in place of 4.15.5; contract servers url is now '/'; /docs sets persistAuthorization false. Supersedes the #19 choice to persist authorization.
- **Reason:** Real Chromium showed 4.15.5 cannot render the OpenAPI 3.1.0 contract (no operations), the fixed http://localhost:8000 server sent Execute cross-origin and ignored API_PORT, and persistAuthorization copied the bearer token into localStorage, which the frontend spec forbids. All three are reversible one-line or asset swaps, so no ADR.

## D-0079 · decision · 2026-11-15 18:26

- **Stage:** 4
- **Title:** Pinned browser-test stack in requirements-test.txt (#22)
- **Decision:** requirements-test.txt = requirements.txt plus pytest-playwright 0.10.0, playwright 1.65.2, greenlet 3.5.6; a test asserts the installed versions match. The Docker image keeps installing only requirements.txt. The browser marker is strict and browser cases run in the default suite; a missing Chromium errors (automated test).
- **Reason:** Ticket #22 requires a reproducible pinned setup and explicit failure instead of skipping, without adding about 50 MB of browser tooling to the service image.

## X-0022 · ai-correction · 2026-11-15 18:26

- **Stage:** 4
- **Ticket:** #22
- **Produced:** Browser test for SW-01/03/05 left inventory cells unchecked (collapsed state, declared responses, validation title, masked value)
- **Fault:** Rows were mapped as executed on partial assertions
- **Fix SHA:** 8ffd93b
- **Found by:** review-agent

## X-0023 · ai-correction · 2026-11-15 18:26

- **Stage:** 4
- **Ticket:** #22
- **Produced:** Explicit failure without Chromium was shown by a one-off run, not a test
- **Fault:** Acceptance criterion lacked an automated check
- **Fix SHA:** 8ffd93b
- **Found by:** review-agent

## X-0024 · ai-correction · 2026-11-15 18:27

- **Stage:** 4
- **Ticket:** #22
- **Produced:** docs/control-inventory.md said every control the service offers is listed; it and tests/test_control_inventory.py cited no course chapter
- **Fault:** Wording broader than the executed rows; course-citation rule missed
- **Fix SHA:** 8ffd93b
- **Found by:** review-agent

## X-0025 · ai-correction · 2026-11-15 18:27

- **Stage:** 4
- **Ticket:** #22
- **Produced:** Repeated expect_response and storage assertions; fixture named origin also seeded the database
- **Fault:** Duplicated code and an unclear fixture name
- **Fix SHA:** 8ffd93b
- **Found by:** review-agent

## X-0026 · ai-correction · 2026-11-15 18:27

- **Stage:** 4
- **Ticket:** #22
- **Produced:** First browser test draft asserted on helper calls that took the token, so assertion rewriting printed it on failure
- **Fault:** Credential exposure in test reports
- **Fix SHA:** 5665ead
- **Found by:** review-agent

## D-0080 · decision · 2026-11-15 18:27

- **Stage:** 4
- **Title:** Class alignment #22
- **Decision:** Matches the pattern: Listing 2.3's schema_for is reused through tests/contract.validate_response on the actual responses Chromium captured, and the test asserts at the public boundary (rendered values, HTTP, SQL readback) per Ch. 5 §5.5. Departures: the client is real Chromium driving Swagger UI rather than urllib, and results are also checked against the database.
- **Reason:** Ticket #22 extends conformance to browser interactions plus persisted invariants; live_server and dbfixtures are reused, so no fake service is introduced.

## X-0027 · ai-correction · 2026-11-15 18:41

- **Stage:** 4
- **Ticket:** #23
- **Produced:** ScenarioHistory.points accepted any first point, so a history not starting at growth 100 with null rolling values was contract-valid
- **Fault:** Schema formalized item shape only, not the base-date semantics the ticket asks JSON Schema to express
- **Fix SHA:** 2ecdbd3
- **Found by:** review-agent

## X-0028 · ai-correction · 2026-11-15 18:41

- **Stage:** 4
- **Ticket:** #23
- **Produced:** risk.growth_index took a base argument no caller overrode
- **Fault:** Speculative generality beyond the fixed growth base 100
- **Fix SHA:** 8ea84c2
- **Found by:** review-agent

## X-0029 · ai-correction · 2026-11-15 18:41

- **Stage:** 4
- **Ticket:** #23
- **Produced:** fixture.py repeated prices-v1 in DEFAULT_FIXTURE, DEFAULT_FIXTURE_NAME and the SUPPORTED_FIXTURES key
- **Fault:** Duplicated literal could let the default path and name drift apart
- **Fix SHA:** 8ea84c2
- **Found by:** review-agent

## D-0081 · decision · 2026-11-15 18:41

- **Stage:** 4
- **Title:** Scenario history contract and fixture selection (#23)
- **Decision:** Optional closed ScenarioHistory on READY results only, with const method fields (fixed weights, daily rebalancing, fractional positions, no costs) and a pinned base point; fixture chosen by CLEARFOLIO_PRICE_FIXTURE/PRICE_FIXTURE at composition (prices-v1 default, prices-demo-v2 opt-in); no migration; GET returns stored JSON. Rejected review points: point count/order/warm-up stay server-tested (not expressible against observationCount), duplicated expectation literals kept for independence, ValueError on non-positive growth kept as fail-closed
- **Reason:** Compatible contract evolution (Ch. 3), snapshot rule (ADR-0006); JSONB already holds results

## D-0082 · decision · 2026-11-15 18:41

- **Stage:** 4
- **Title:** Class alignment #23
- **Decision:** Matches the pattern: contract updated first and responses validated with schema_for/validate_response (Ch. 2 listing 2.3) in pytest, browser and restart runs; one pure return sequence in clearfolio/risk.py with no Flask/DB imports, orchestrated by ProposalService (Ch. 5 Event.reserve/EncoreService.reserve); standalone restart script extended, outside pytest (Ch. 6, A2 run_restart.py). Departures: no new migration; old READY results without history stay valid; post-restart service runs prices-v1 to prove no recompute
- **Reason:** Existing JSONB column holds history (Ch. 6 migrations only for schema change); ADR-0006 snapshots are immutable so no read-time backfill; contract evolution is compatible per Ch. 3 v1.1

## X-0030 · ai-correction · 2026-11-15 19:02

- **Stage:** 4
- **Ticket:** #24
- **Produced:** tests/test_browser_workspace.py WS-10 held the obsolete Group 1 response, but the page aborted it, so the generation guard was never reached
- **Fault:** the test could not fail if the context-generation guard were removed
- **Fix SHA:** ea293a1
- **Found by:** review-agent

## X-0031 · ai-correction · 2026-11-15 19:02

- **Stage:** 4
- **Ticket:** #24
- **Produced:** workspace.js network-error, invalid-response, 503 and bootstrap-failure branches were untested
- **Fault:** the ticket requires every loading, error and recovery state to be browser-tested; added WS-14 to WS-17 with targeted response control
- **Fix SHA:** ea293a1
- **Found by:** review-agent

## X-0032 · ai-correction · 2026-11-15 19:02

- **Stage:** 4
- **Ticket:** #24
- **Produced:** workspace.js explained every 404 as the caller not being a member of the group
- **Fault:** the frontend must hold no authoritative permission rule, and 404 has other causes; the text now reports only what the service answered
- **Fix SHA:** ea293a1
- **Found by:** review-agent

## X-0033 · ai-correction · 2026-11-15 19:02

- **Stage:** 4
- **Ticket:** #24
- **Produced:** routes/workspace.py docstring and README said the bootstrap is served only for a loopback host
- **Fault:** the Host header is client-controlled; loopback is enforced by the 127.0.0.1-only Compose publish, and the check is a DNS-rebinding guard; wording corrected
- **Fix SHA:** ea293a1
- **Found by:** review-agent

## X-0034 · ai-correction · 2026-11-15 19:02

- **Stage:** 4
- **Ticket:** #24
- **Produced:** services/demo.py rebuilt g{group}-{suffix} subjects and its own group tuple
- **Fault:** seed and demo could drift; both now use seed.subject_name and SEEDED_GROUPS
- **Fix SHA:** ea293a1
- **Found by:** review-agent

## X-0035 · ai-correction · 2026-11-15 19:02

- **Stage:** 4
- **Ticket:** #24
- **Produced:** tests/test_demo_launcher.py compared ordinary-project snapshots that could both read unavailable
- **Fault:** equal failure strings prove nothing; the test now requires the ordinary server to be reachable
- **Fix SHA:** ea293a1
- **Found by:** review-agent

## X-0036 · ai-correction · 2026-11-15 19:02

- **Stage:** 4
- **Ticket:** #24
- **Produced:** README Run the tests: the launcher sentence ran into the inventory sentence
- **Fault:** formatting slip; re-wrapped
- **Fix SHA:** ea293a1
- **Found by:** review-agent

## D-0083 · decision · 2026-11-15 19:02

- **Stage:** 4
- **Title:** Demo launcher: separate Compose project, per-launch secret and launch id (#24)
- **Decision:** scripts/demo.py runs compose.demo.yaml as project clearfolio-demo (API 127.0.0.1:8387, DB 127.0.0.1:55387, volume demo-postgres, fixture prices-demo-v2). --prepare builds and pulls online; normal launches use --no-build --pull never, keep the volume and force-recreate only the API with a random signing secret and launch id passed through the launcher's process environment. The API prepares the eight seeded one-hour tokens at startup in memory and serves them from a no-store /demo/bootstrap only when CLEARFOLIO_DEMO_MODE=1. The launcher opens the discovered origin only when the bootstrap reports its launch id. --project must start with clearfolio-demo.
- **Reason:** Isolates rehearsals from the ordinary project and its .env, makes rerun-and-reload the single recovery for expired or stale tokens, and prevents opening an unrelated healthy listener; the prefix guard keeps --fresh from deleting another project's volume while allowing disposable test projects.

## D-0084 · decision · 2026-11-15 19:02

- **Stage:** 4
- **Title:** Class alignment #24
- **Decision:** Matches the pattern: frontend/ is a same-origin static client served by a thin blueprint registered at the composition root (Ch. 5 app.py: translators only, no rules); demo tokens are issued server-side at startup like Ch. 8 issue(), and every portfolio read still passes the authenticated() style verify plus database membership; the demo volume persists across relaunches like Assignment 2's restart run. Departures: HS256 shared secret and database roles instead of RS256 and route scopes; the static client sits beside the three backend layers; launcher and Compose orchestration have no course example.
- **Reason:** HS256 and database roles follow ADR-0004; a same-origin client without a build step is the spec's accepted frontend boundary; the orchestration gap is noted in the class-alignment comment and filled with online preparation separated from offline launch.

## X-0037 · ai-correction · 2026-11-15 19:17

- **Stage:** 4
- **Ticket:** #25
- **Produced:** frontend/workspace.js createProposal sent 500/502/503/504 through explain(), which said the read failed or told the user to select Create proposal again
- **Fault:** A server or gateway failure on the non-idempotent draft POST does not confirm that nothing was saved; the ticket forbids presenting an interruption as a confirmed business failure
- **Fix SHA:** c886cd6
- **Found by:** review-agent

## X-0038 · ai-correction · 2026-11-15 19:17

- **Stage:** 4
- **Ticket:** #25
- **Produced:** frontend/workspace.js onContextChange cleared the portfolio and proposal views but left the request-and-result disclosure showing the prior identity's response body until a new response landed
- **Fault:** The ticket requires clearing protected or obsolete views on identity or group change; a superseded response never refilled it, so stale protected JSON could stay
- **Fix SHA:** c886cd6
- **Found by:** review-agent

## X-0039 · ai-correction · 2026-11-15 19:17

- **Stage:** 4
- **Ticket:** #25
- **Produced:** frontend/workspace.js let Open, the remembered selector and Refresh proposal run while a draft POST was in flight, and the selection guard then hid a lost create's may-have-been-created message
- **Fault:** The uncertainty notice is required whenever a create loses its response; a same-context lookup could suppress it
- **Fix SHA:** c886cd6
- **Found by:** review-agent

## X-0040 · ai-correction · 2026-11-15 19:17

- **Stage:** 4
- **Ticket:** #25
- **Produced:** tests/test_browser_proposals.py proved 401 and 404 only for proposal reads
- **Fault:** The ticket requires real backend rejection paths for the create request as well; added PR-15 (outsider 404, no-token 401 on Create) and PR-16 (Create 503)
- **Fix SHA:** c886cd6
- **Found by:** review-agent

## X-0041 · ai-correction · 2026-11-15 19:17

- **Stage:** 4
- **Ticket:** #25
- **Produced:** frontend/workspace.js kept the portfolio counter named generation beside contextGeneration and proposalGeneration, and explain() began a 400/422 text with a space when the body had no message
- **Fault:** Mysterious Name smell and a formatting defect; renamed to portfolioGeneration and built the message prefix only when present
- **Fix SHA:** c886cd6
- **Found by:** review-agent

## D-0085 · decision · 2026-11-15 19:17

- **Stage:** 4
- **Title:** Class alignment #25
- **Decision:** Matches the pattern: the workspace only collects input and renders the service's saved proposal (Ch. 5 Event.reserve/EncoreService.reserve split kept in domain and service, routes unchanged); every open, select, refresh and context change re-reads under the current token and shows the real 401/404 (Ch. 8 authenticated/requires_scope, server-side); contract errors are shown as refusals while a lost or 5xx create is an unknown outcome (Ch. 3 error contract). Departures: drafting reserves nothing, unlike Event.reserve; per-tab group-scoped remembered IDs are lookup candidates, not scopes; the draft POST is never retried, unlike the Ch. 3 retry-with-same-key rule. Review rejected: refactoring portfolio/proposal duplication (keeps #24 code stable), showing latest analysis status (needed to prove DRAFT stays unresolved when READY), extra late-response tests for Open and Refresh (same loadProposal guard as PR-12), leading-zero and too-large rejections (explained, not coerced).
- **Reason:** ADR-0004 (database membership replaces route scopes), ADR-0005 (only commit is idempotency-protected), ADR-0006 (no separate approval state); the ticket's non-reserving draft and no-auto-retry rules

## X-0042 · ai-correction · 2026-11-15 19:36

- **Stage:** 4
- **Ticket:** #26
- **Produced:** analyze() checked scenarioGeneration and reviewScenarios applied a captured select ID, so a scenario read started during or after an Analyze could supersede its outcome or revert a newer user choice
- **Fault:** one generation counter served two owners (the Analyze POST and individual scenario reads); the select option captured state before an await
- **Fix SHA:** 317cba8
- **Found by:** review-agent

## X-0043 · ai-correction · 2026-11-15 19:37

- **Stage:** 4
- **Ticket:** #26
- **Produced:** loadScenario cleared the tables on a real 401/404 but kept the proposal's scenario summaries in the selector
- **Fault:** only the Analyze and proposal-read paths reset the whole review; the scenario-read path cleared the result alone
- **Fix SHA:** 317cba8
- **Found by:** review-agent

## X-0044 · ai-correction · 2026-11-15 19:37

- **Stage:** 4
- **Ticket:** #26
- **Produced:** loadProposal reset the scenario review on any failure, including no response and 5xx on a re-read of the same proposal
- **Fault:** treated a transient outage like a refusal, contradicting the rule to keep the selected snapshot when refreshing proposal data
- **Fix SHA:** 317cba8
- **Found by:** review-agent

## X-0045 · ai-correction · 2026-11-15 19:37

- **Stage:** 4
- **Ticket:** #26
- **Produced:** SC-08 lacked the expected-error-demo marker; SC-04, SC-10 and SC-11 described behaviour or cross-references instead of control states
- **Fault:** rows written from the test flow rather than against the Extending-the-inventory rules 1-2
- **Fix SHA:** 317cba8
- **Found by:** review-agent

## D-0086 · decision · 2026-11-15 19:37

- **Stage:** 4
- **Title:** Class alignment #26
- **Decision:** Matches the pattern: Analyze follows the Location of its own 202 (proposal p3 §6, ADR-0002) with READY on the first read and no staged delay; the review shows the saved analyzed snapshot with analyzed, draft and live versions told apart and never rewritten by live refreshes (Ch. 7 §7.1.3 versions, A2 snapshot(), ADR-0006); 409 codes, legacy absent history, malformed history and non-READY results are separate explicit states (Ch. 3 §§3.6-3.7). Departures: the client tolerates unknown top-level fields (compatible evolution) while still rejecting a present-but-malformed history; opening a proposal auto-reads its latest saved analysis as a default selection.
- **Reason:** Tolerant reading follows Ch. 3's compatible-evolution rule; the default selection is a display convenience and every choice is still read again from the service. Rejected review findings: an explicit scenario refresh reports its own failure; a late Analyze after a context change is discarded as the ticket requires.

## X-0046 · ai-correction · 2026-11-15 23:43

- **Stage:** 4
- **Ticket:** #28
- **Produced:** The commit area cleared its receipt, error and Outcome unknown banner only on group or identity changes
- **Fault:** Opening or creating another proposal left the previous proposal's receipt or refusal on screen beside the new proposal
- **Fix SHA:** dd7ec6f
- **Found by:** review-agent

## X-0047 · ai-correction · 2026-11-15 23:43

- **Stage:** 4
- **Ticket:** #28
- **Produced:** Retry/replay last commit was disabled only while a commit was in flight
- **Fault:** A replay mutation could be sent while the Analyze POST was in flight, unlike Commit proposal
- **Fix SHA:** dd7ec6f
- **Found by:** review-agent

## X-0048 · ai-correction · 2026-11-15 23:43

- **Stage:** 4
- **Ticket:** #28
- **Produced:** tests/test_browser_commit.py named its ledger, balance and outcome snapshot helper state()
- **Fault:** The name did not say what was compared (Mysterious Name smell)
- **Fix SHA:** dd7ec6f
- **Found by:** review-agent

## D-0087 · decision · 2026-11-15 23:43

- **Stage:** 4
- **Title:** Class alignment #28
- **Decision:** Matches the pattern: the page freezes method, path, group, body bytes and Idempotency-Key per Commit click and Retry/replay resends exactly them (Ch.3 listing 3.1 replay of stored status/body, business failures included); browser rows prove one ledger row per commit under the row-locked atomic outcome (Ch.7 reserve_pessimistic, A2 claim_key/save_outcome); member 403 and per-replay reauthorization come from the service (Ch.8 requires_scope). Departures: lost or 5xx/invalid responses are Outcome unknown and block a new key for the same proposal until replayed; late responses after a context change are never shown and stay unresolved; frozen attempts live in page memory per group, not across reloads. Rejected review findings: reload persistence, late-201 display, clearing the frozen attempt on 401/404, the unexercised IDEMPOTENCY_KEY_REUSED branch, extracting a clear-protected-views helper and a code map for conflictText.
- **Reason:** ADR-0005 keeps durable group-scoped keys, authorization before replay and 409 for changed-request reuse; ADR-0003 keeps the atomic outcome under the lock; ADR-0004 keeps backend roles authoritative. The spec forbids a new key for an uncertain attempt and showing obsolete-context outcomes; it does not require reload persistence, and the frozen attempt must stay replayable after access failures.

## X-0049 · ai-correction · 2026-11-15 23:56

- **Stage:** 4
- **Ticket:** #29
- **Produced:** 9695f77 wrote the Analyze again / review / Commit recovery sentence three times in frontend/workspace.js (stale label, commit note, STALE_PORTFOLIO conflict text)
- **Fault:** Duplicated user-facing guidance could drift between the three places that explain one recovery path
- **Fix SHA:** 29c4941
- **Found by:** review-agent

## D-0088 · decision · 2026-11-15 23:56

- **Stage:** 4
- **Title:** Refused stale scenarios are not offered for Commit again
- **Decision:** After a 409 STALE_PORTFOLIO shown in a tab, that scenario keeps its evidence under a refusal label and Commit proposal is disabled for it; recovery is Analyze again then a separate Commit with a new key. The label is per-tab page memory; late commit responses after a selection change are ignored and left for Retry/replay. Rejected review findings: chart attachment (no chart is rendered yet), persisting the label across reloads (would need a listing operation the spec forbids), clearing refusals, message-chain and data-clump smells (minor at this size).
- **Reason:** Versions only grow, so resending a refused scenario can only fail again (ADR-0003, ADR-0006); the service still decides every commit

## D-0089 · decision · 2026-11-15 23:56

- **Stage:** 4
- **Title:** Class alignment #29
- **Decision:** Matches the pattern: each tab sends the scenario and expectedVersion it reviewed (optimistic version check across think time, storage.py save_versioned) under the existing portfolio lock (reserve_pessimistic); the stale 409 is shown with evidence kept; replay returns the stored failure for its key (listing_3_1 lines 43-50). Departures: no automatic reload-and-retry loop as in reserve_optimistic; a refused scenario is not offered for Commit again; recovery state lives only in frontend/.
- **Reason:** ADR-0006 requires renewed review and explicit approval rather than retry; ADR-0003 keeps lock and version; ADR-0005 keeps durable per-key outcomes; the ticket confines recovery to the frontend

## X-0050 · ai-correction · 2026-11-16 00:37

- **Stage:** 4
- **Ticket:** #27
- **Produced:** frontend/workspace.js isHistory accepted a null rolling value after the 20-return warm-up, or a value inside it, and would plot it
- **Fault:** Malformed-history validation checked value ranges and endpoints but not the null-iff-warm-up rule the ticket fixes (null through 2026-09-20, defined from 2026-09-21)
- **Fix SHA:** 804198d
- **Found by:** review-agent

## X-0051 · ai-correction · 2026-11-16 00:37

- **Stage:** 4
- **Ticket:** #27
- **Produced:** frontend/history-chart.js tested chart.key === growthIndex for the SVG title and readout ids, and listed the readout ids twice
- **Fault:** Per-chart labels lived in branches instead of the CHARTS table, so a change meant edits in several places
- **Fix SHA:** 804198d
- **Found by:** review-agent

## D-0090 · decision · 2026-11-16 00:37

- **Stage:** 4
- **Title:** Class alignment #27
- **Decision:** Matches the posted pattern: the workspace plots only the persisted ScenarioHistory from GET /groups/{g}/scenarios/{s}; history-chart.js computes no return, weight, growth or volatility (only axis geometry from unrounded saved values; labels alone are rounded). Browser tests validate each read with the contract schema, compare it with the SQL-stored JSON and ticket 27's independent literals, and compare plotted vertices, readout and table cells with that response. Charts render and clear in the same task as the tables; legacy READY keeps tables and commit eligibility. Review (run on failed/27): fixed the warm-up-shape validation and the repeated chart-kind switches; rejected splitting HC-06 into one row per state, the narrow label overflow concern, the closed-by-default data table, click-to-inspect as scope creep, and the test-side duplicate geometry formula.
- **Reason:** Listing 5.1 and service.py: one copy of each financial rule behind the service; listing 2.3 schema_for: validate real responses against the contract. Adaptation: two SVG line views, a keyboard inspector and an HTML table; no backend or contract change (ADR-0006, spec 21 F10).

## D-0091 · decision · 2026-11-16 00:37

- **Stage:** 4
- **Title:** Accept failed/27 by cherry-pick
- **Decision:** Ticket 27 failed the driver's class-alignment check only: the Class alignment comment on the issue came from a killed earlier run, before this run's claim. The owner chose to accept the branch. Its two code commits were cherry-picked onto main after tickets 28 and 29 (three additive conflicts in workspace.css, workspace.js and test_control_inventory.py, resolved by keeping both sides), the full suite passed (642 passed, Chromium included), and the journal entries were re-recorded with the new fix SHA instead of merging the branch's journal.
- **Reason:** A merge would conflict in the append-only journal, which is written only through journal.py; failed/27 is kept unchanged.

## X-0052 · ai-correction · 2026-11-16 00:49

- **Stage:** 4
- **Ticket:** #30
- **Produced:** tests/test_demo_launcher.py built IMAGES by calling load_launcher() twice at import time
- **Fault:** duplicate module execution of scripts/demo.py for two constants
- **Fix SHA:** 2a08de8
- **Found by:** review-agent

## X-0053 · ai-correction · 2026-11-16 00:49

- **Stage:** 4
- **Ticket:** #30
- **Produced:** tests/test_submission_package.py resolved relative doc links with a pop-or-append expression statement
- **Fault:** unclear expression-statement hack; posixpath.normpath does the same job
- **Fix SHA:** 2a08de8
- **Found by:** review-agent

## X-0054 · ai-correction · 2026-11-16 00:49

- **Stage:** 4
- **Ticket:** #30
- **Produced:** tests/test_frontend_boundary.py banned only urllib.request, requests, http.client, httpx, socket and aiohttp imports
- **Fault:** urllib3, smtplib, ftplib, xmlrpc and __import__ would have passed the offline-capability source check
- **Fix SHA:** 2a08de8
- **Found by:** review-agent

## X-0055 · ai-correction · 2026-11-16 00:49

- **Stage:** 4
- **Ticket:** #30
- **Produced:** docs/control-inventory.md row LA-05 named the excluded internal folder outside an HTML comment
- **Fault:** submitted docs must not reference excluded material; caught by the new package test once the row was committed
- **Fix SHA:** 2a08de8
- **Found by:** review-agent

## I-0069 · issue · 2026-11-16 00:49

- **Stage:** 4
- **Title:** Docker internal network cannot publish the demo port
- **Body:** Probe: a container on a docker network created with --internal and -p 127.0.0.1:58999:8000 refused host connections (Docker 29.8.2, Desktop). Container egress therefore cannot be cut while keeping the loopback origin. Worked around: offline is shown by no Docker image pull/build/tag event during launch with --no-build --pull never and unchanged image ids, Chromium with --host-resolver-rules that fail every host name plus a route gate recording zero non-origin requests, and a source check that the backend imports no outbound network client.
- **Ticket:** #30

## D-0092 · decision · 2026-11-16 00:49

- **Stage:** 4
- **Title:** Class alignment #30
- **Decision:** Matches the pattern: the offline rehearsal and package checks extend Ch. 2 s2.8 conformance (real responses, contract schema, SQL readback) to the launched demo; the restart run keeps Assignment 2's standalone shape and now also proves a legacy snapshot unchanged across a second commit and a DB container restart; the boundary test keeps finance and authorization single-sourced in the backend (listing 5.1). Departure: container egress was not cut (Docker internal networks drop published ports); offline is shown at the image, browser and source levels instead.
- **Reason:** Verification ticket; ADR-0003/0005/0006 unchanged and the client adds no commit policy. The egress limit is an environment constraint recorded as a journal issue.

## D-0093 · decision · 2026-11-16 14:41

- **Title:** Realign the learning editions to c4f333e and lead the demo with the workspace
- **Decision:** The walkthrough and demo guide now describe c4f333e: the demo runs in the workspace launched by scripts/demo.py (prices-demo-v2), with Swagger and curl on the ordinary stack as backup; anchors, the layer table, history and drill callers were updated, and the 40bad73 editions are archived under _internal/learning/archive/40bad73.
- **Reason:** Fifty commits since 40bad73 added the saved history, the workspace and the demo launcher, so the old guide quoted prices-v1 numbers, deferred a client that shipped and skipped the launcher. The workspace sequence, races and curl fallback were rehearsed against the current code before the demo.

## D-0094 · decision · 2026-11-16 14:56

- **Title:** Give the learning editions one emphasis vocabulary in HTML and Word
- **Decision:** Bold lead labels are classified once in the toolkit theme (do, say, state, look, verify, recover, optional, topic; plum reserved for spoken lines) and rendered the same way by both exporters, with step timing badges, code captions and a Word Summary style; both learning docs had the emphasis pass applied and were rebuilt in place after the owner approved the visual check.
- **Reason:** Both editions read as one flat run of dark text and Word showed every Q&A summary as a heading. Review fixed eight toolkit findings (label near-miss too broad, pipe in code splitting headings, duplicate Word borders, summary class mismatch, hard-coded Expect, CSS not generated from the theme, inherited caption keys, quotation lint gaps) and nine content findings, including a missing profile switch in demo step 7 and tab B's starting profile; a fact lock showed no code, link, number or UI string was lost.

## I-0070 · issue · 2026-11-16 15:44

- **Title:** Submission zip suite failed outside a git checkout
- **Body:** In an unzipped copy of dist/clearfolio-submission.zip, python3 -m pytest gave 606 passed, 8 failed: test_runtime_demo_files_go_into_the_submission ran git check-attr, which exits 128 without git metadata. The test now asserts each file is present and checks export-ignore only when .git exists (4fc86b5); the zip was rebuilt.

## D-0095 · decision · 2026-11-26 22:14

- **Stage:** 0
- **Title:** Final-phase source infrastructure
- **Decision:** Execute the consolidated SOEN387 source-mapping plan (SHA-256 70fb2031e54ef8006f0b92a2f131151b39867c1daf9505409209d2679ba76970), DEC-01 to DEC-19, as the ClearFolio track. Earlier owner decisions carry over: Q1 kept (DEC-13, book draft primary for Ch. 12, supplementary for Ch. 9-11, with the provenance caveat); Q2 kept (DEC-15, Codex stage runbooks for ClearFolio only); Q3 (defer the catalog pass) superseded by DEC-01; Q4 kept with the DEC-04 wording (A2 pin 971c1f4 is the last pushed A2 revision, matching every existing ClearFolio line citation, never the graded revision).
- **Reason:** User approved plan 70fb2031 in thread T-C on 2026-11-26. The final phase covers Chapters 8-12, which the existing source infrastructure does not; the plan is the single authority for scope, sequence and ownership, and repo conventions still govern.

## D-0096 · decision · 2026-11-26 22:14

- **Stage:** 0
- **Title:** S1 catalog receipt
- **Decision:** The KB catalog now holds the section 'Assignment 3 and course-project final intake - 2026-11-26' with 19 rows (18 Moodle-receipt files and the book draft). Receipt derived from the file on 2026-11-26: postwrite SHA-256 181d8e4af37df6456d6d1cf2a858a17cf8286e0d765a55083c4889002a0b4ac4 (39,712 B); the first 32,376 B hash to the prewrite 320bb2e07f6bf42c942f036e905ddf3fccbf28d675748e1891bf6e51aaf53a47, so the change is append-only; the intro paragraph records the owner's in-thread approval and the prewrite hash.
- **Reason:** DEC-01 requires the receipt in both journals; it is read from the file, not from the catalog thread's message, so C2 and C4 can rely on the new rows as finding aids.

## I-0071 · issue · 2026-11-26 22:22

- **Stage:** 0
- **Title:** Final outline weight conflict
- **Body:** Outline 4721261 (SHA-256 778cfd89b809…, 6 pp) gives the Milestone 10% in the checkpoint table (p3) and the section 7 text (p5), but the total line on p4 says Proposal 5% + Milestone 5% + Demo 10% = 20% (5+10+10 would be 25). The section 7 rubric weights sum to 100. The CP register uses only the section 7 weights and states the conflict neutrally. Section 7 also says the defense gates the mark 'see Section 8', which section 8 does not say. Not resolved: needs an instructor answer; no requirement depends on it.

## I-0072 · issue · 2026-11-26 22:34

- **Stage:** 0
- **Title:** AI correction: CR-15
- **Body:** Produced: the Stage 1-2 course-references row for restart durability cited Ch. 6 section 6.9 p15 ('What durability cannot buy'). Fault: wrong section; restart survival is section 6.6, pp13-14. Found by the C4(a) evidence pass reopening the original. Fix: e0bd12d.

## I-0073 · issue · 2026-11-26 22:34

- **Stage:** 0
- **Title:** AI correction: CR-17
- **Body:** Produced: the Stage 1-2 row cited Ch. 7 section 7.1.4 at p9. Fault: off-by-one page; 7.1.4 starts on p8. Found by the C4(a) evidence pass reopening the original. Fix: e0bd12d.

## I-0074 · issue · 2026-11-26 22:34

- **Stage:** 0
- **Title:** AI correction: CR-19
- **Body:** Produced: the Stage 1-2 row for the race harness cited Ch. 7 section 7.1.6 p12, which is the ACID summary table. Fault: wrong locator; the barrier race is Listing 7.3 on p11 (rechecked by the main thread). Found by the C4(a) evidence pass. Fix: e0bd12d.

## D-0097 · decision · 2026-11-26 22:44

- **Stage:** 0
- **Title:** Pause the final-phase source work and hand off to Codex
- **Decision:** Claude's ClearFolio track stops after C5 and C4 (last work commit 34a251d). Codex resumes at C6 from _internal/docs/final-phase-handoff.md, which lists what is done, the remaining plan steps (C6, C7, F), open issues and a ready Codex prompt. V3-R4 and V3-R5 are skipped unless the owner says otherwise. No push.
- **Reason:** Owner request in thread T-C on 2026-11-26: the owner's Claude usage is nearly spent, so the final steps move to Codex at a clean point with every finished step committed.

## D-0098 · decision · 2026-11-26 23:21

- **Stage:** 0
- **Title:** Final-phase CP requirement register
- **Decision:** Use the 44 CP IDs in docs/requirements.md section 10 for final-phase traceability. Outline 4721261 and proposal pp2–5 govern; the status column records what the checkout currently demonstrates.
- **Reason:** The owner approved the CP register in C3 (890363a). The coverage index contains every ID. I-0071 records the unresolved outline weight discrepancy.

## D-0099 · decision · 2026-11-26 23:21

- **Stage:** 0
- **Title:** Course evidence format and authority order
- **Decision:** Keep one CR row per finding with its CP IDs, original page or code locator, support class, application and verification state. Follow DEC-07 and DEC-14. Start with the outline and proposal for requirements, then use chapter notes, book draft within DEC-13, reference code with provenance caveats, and tutorials. Use slides and other finding aids to locate originals.
- **Reason:** This preserves the distinction between requirements, course teaching, project extensions and gaps when evidence is reused in design, tickets, reviews and the report.

## D-0100 · decision · 2026-11-26 23:21

- **Stage:** 0
- **Title:** Assignment 2 evidence pin
- **Decision:** Use <A2> at 971c1f4, the last pushed Assignment 2 revision, for versioned evidence. Treat that repository as the owner's prior work and as a pattern source.
- **Reason:** DEC-04 and D-0095 record the accepted revision, which matches the existing ClearFolio citations. The pin reaches tracked Git content only.

## D-0101 · decision · 2026-11-26 23:21

- **Stage:** 0
- **Title:** Chapter 12 book draft provenance
- **Decision:** Use the book draft as the primary Chapter 12 source and as supplementary reading for Chapters 9–11, where the notes win on differences. Include the provenance caveat with citations: removed from Moodle, last seen 2026-11-17.
- **Reason:** DEC-13 and the source register record the book's role. No standalone Chapter 12 notes or slides were found in the 2026-11-26 scan.

## D-0102 · decision · 2026-11-26 23:21

- **Stage:** 0
- **Title:** Final-phase Codex verification and runbook scope
- **Decision:** Use the ClearFolio Codex runbooks when the owner activates Codex. Record the checks run in the same session, including V1, V2 and V4-C1 for this handoff, and preserve the authorization gates before publishing or starting the final cross-check.
- **Reason:** DEC-11 and DEC-15 define Codex scope, and the final-phase handoff authorizes this session to perform the checks. The full suite and local commits remain pending.

## D-0103 · decision · 2026-11-26 23:21

- **Stage:** 0
- **Title:** Final-phase source verification results
- **Decision:** Record C6.0 as completed in the prior session. In this Codex session, V1 reopened ten sampled rows (seed 387), found all 44 CP IDs, completed five manual rehashes, matched the outline digest beginning 778cfd89, and ran a silent verify. V2 answered all eight probes, including the missing-drive result. V3-R4 and V3-R5 were skipped for the Claude usage limit. V4-C1 passed after the bare alias fix. V4-C3 is partial. The archive built from HEAD d851acf71af0a673d873dd43c832bbcaa6de78dd and passed integrity and package tests. Source verify was silent, 71 targeted tests passed, and the owner accepted the privacy scan command examples as the only matches.
- **Reason:** The verified V1 and C1 worktree changes are on top of d851acf with patch SHA-256 ab6a6868fdbcfa0d7e72041528caa66e8856709062a93ba50e9394ceb44c5382. The full suite was unavailable because Docker and local PostgreSQL TCP access were denied. Local staging was denied, so the verification has no committed fix SHA yet. C7 remains pending.

## I-0075 · issue · 2026-11-26 23:21

- **Stage:** 0
- **Title:** Excluded final-phase course material
- **Body:** The New-Content/chap8-9.pdf file is the same Python/Flask primer as 90-review-needed/chapters-08-09-python-flask.pdf (digest begins d10bc37d). Keep both out of the evidence register. The current final-phase requirement outline is Moodle 4721261. The earlier duplicate outline is superseded. Slide decks and the Chapters 1–7 review are finding aids.

## I-0076 · issue · 2026-11-26 23:21

- **Stage:** 0
- **Title:** Open final-phase course evidence gaps
- **Body:** CR-72 (CP-26) leaves durable RUNNING recovery and claim ownership for the grill. CR-73 (CP-27, CP-34) leaves the definition, location and retry treatment of date alignment validation for the grill. CR-74 (CP-15) leaves the scope, interface and dependency checks for worker health for the grill. The stage plan carries these questions forward.

## I-0077 · issue · 2026-11-26 23:21

- **Stage:** 0
- **Title:** Local review plugin model override
- **Body:** The local code-review plugin at version 1.3.2 pins both review axes to Sonnet. This matches the local edit described in plan section 5.4. The plugin is outside the ClearFolio track's ownership.

## I-0078 · issue · 2026-11-26 23:21

- **Stage:** 0
- **Title:** DEC-19 course KB follow-ups
- **Body:** Owner follow-ups under DEC-19: README.md lines 3, 13–15 and 48 still route readers to the stale Chapters 8–9 primer. Context issues OPEN-003 and OPEN-005 need dated status notes. Resolution requires dated instructor evidence under the KB rules. The final-phase source workflow uses the registered notes and the S1 catalog section.

## I-0079 · issue · 2026-11-26 23:21

- **Stage:** 0
- **Title:** Chapter 9 listing and refund evidence differences
- **Body:** The original Chapter 9 notes place Listing 9.2 on PDF pp12–13 and Listing 9.3 on pp13–15, with enqueue and __exit__ on p15. These ranges update the locators in plan section 5.2 for later comparison. The failure table on p8 assigns needs_refund to the reservation, while the reference worker marks the outbox entry at worker.py L76 and leaves the hold state unchanged. Cite the distinction if used in design or the cross-check.

## I-0080 · issue · 2026-11-26 23:21

- **Stage:** 0
- **Title:** Final-phase verification and commit access gap
- **Body:** The Docker socket denied docker compose up -d --wait db, local PostgreSQL TCP access was denied, and Git could not create .git/index.lock. V4-C3's full suite and C7's local commits are pending. After committing the approved CR-08, CR-24, CR-50 and CR-63 edits, record them separately as correction issue entries with the actual fix SHA. Then complete C7.5 and check the Assignment 3 A7-done marker before starting F.

## I-0081 · issue · 2026-11-26 23:27

- **Stage:** 0
- **Title:** AI correction: CR-08
- **Body:** Produced: the C4 evidence pass (AI). Fault: The V1 recheck found the row's course locator too narrow: it cited Ch. 5 only and an unread p14, while the ClearFolio application also rests on the Ch. 6 repository seam (p2-3) and Ch. 7 PostgreSQL wiring (p8). Found by the V1 independent row recheck (Codex). Fix: a3f3ecc.

## I-0082 · issue · 2026-11-26 23:27

- **Stage:** 0
- **Title:** AI correction: CR-24
- **Body:** Produced: the C4 evidence pass (AI). Fault: The row claimed forged, expired and wrong-audience tokens return 401 but cited only the verification passage; the 401 mapping is Ch. 8 p9 and <Ref>/chapter8/app.py L15-25, now cited. Found by the V1 independent row recheck (Codex). Fix: a3f3ecc.

## I-0083 · issue · 2026-11-26 23:27

- **Stage:** 0
- **Title:** AI correction: CR-50
- **Body:** Produced: the C4 evidence pass (AI). Fault: The row labelled the whole ClearFolio application TAUGHT, including the scenario job and the 202 status URL; the course teaches only the outbox commit, so the job is EXT and the 202 is REQ (CP-25). Found by the V1 independent row recheck (Codex). Fix: a3f3ecc.

## I-0084 · issue · 2026-11-26 23:27

- **Stage:** 0
- **Title:** AI correction: CR-63
- **Body:** Produced: the C4 evidence pass (AI). Fault: The row stated as TAUGHT that date alignment is a domain test, which the course does not say and the grill has not decided; it is now EXT (proposed), with the layer left to the design interview. Found by the V1 independent row recheck (Codex). Fix: a3f3ecc.

## I-0085 · issue · 2026-11-26 23:27

- **Stage:** 0
- **Title:** AI correction: course_source find --src
- **Body:** Produced: the C1 helper (AI). Fault: find --src with a bare folder alias such as <Notes> matched no files because the alias was not treated as a folder prefix. Found by the V4-C1 Codex check. Fix: 197f5a5, with a new test.

## D-0104 · decision · 2026-11-26 23:27

- **Stage:** 0
- **Title:** Final-phase V4-C3 result
- **Decision:** V4-C3 passed on a3f3ecc: docker compose db healthy; full python3 -m pytest 676 passed; course_source.py verify silent; scripts/package_submission.sh wrote dist/clearfolio-submission.zip from a3f3ecc and tests/test_submission_package.py passed; the GoogleDrive and @gmail greps found only the two command examples in the handoff file. This closes the gap recorded in I-0080; V3-R4 and V3-R5 were not run.
- **Reason:** The Codex session could not reach Docker or create git locks; the checks were rerun locally by the owner's request.

## D-0105 · decision · 2026-11-26 23:28

- **Stage:** 0
- **Title:** Final cross-check F
- **Decision:** F passed on 2026-11-26. Shared locators agree between the A3 E- records and the CR rows: 9.4 p6, 9.6 pp7-8, Listing 9.3 pp13-15 (both correct plan section 5.2), Listing 9.4 pp15-16 with SKIP LOCKED p16, book Chapter 12 pp139-147, and the worker.py limits (_resolve marks the outbox entry needs_refund at L76, run_once commits at L99, process_one always POSTs /charges). Ownership: ClearFolio tree clean after commits; A3 work_journal status shows no unresolved changes or gaps; catalog.md still hashes to 181d8e4a; ClearFolio edits stayed in the T-C files plus the owner-requested handoff file. Both handoffs name their next command (/grill-with-docs). Two A3 record differences are left to the A3 thread: E-012 (Ch. 11 p10 keeps the provider out of readiness) and E-014 (chapter7/service.py L66-88 implements jittered backoff).
- **Reason:** Plan step F; A3 wrote Checkpoint A7-done at 2026-11-26 22:31 EST.

## I-0086 · issue · 2026-11-27 15:49

- **Stage:** 2
- **Title:** Final grill: review-workflow proposal meets accepted scope
- **Body:** The owner proposed (2026-11-27) that a reviewer approves or requests changes and the author applies after approval. As written it conflicts with proposal p3 section 7 (only group approvers commit), p5 (commit with an approver), DoD 4 (member 403 on commit) and the accepted frontend scope (spec #21: no new proposal states, reviewer workflows or separate approval operation). The proposals table stores no author. Course evidence is a gap (CR-75). Raised in the grill as scope question R1; findings in _internal/final/final-design.md.

## D-0106 · decision · 2026-11-27 16:44

- **Stage:** 2
- **Title:** Final grill R1: add a review step
- **Decision:** The final phase adds a review step to proposals (owner's choice C, 2026-11-27): a reviewer approves or requests changes, and the author performs the final apply after approval. This supersedes the accepted frontend exclusion of reviewer workflows, new proposal states and a separate approval operation (spec #21). Who applies, what request changes does, when an approval goes stale and what each role sees are follow-up questions before Q4.
- **Reason:** Owner wants the final UI to show a realistic end-to-end review from each person's perspective. Assistant suggested B (author cannot commit own proposal, no new operation); owner chose C. Requirements touched: CP-04, CP-20, CP-23, CP-33, CP-01, CP-11; proposal p3 section 7 and p5, DoD 4. Course evidence: gap CR-75; closest CR-26 (Ch. 8 8.5 p7). GitHub PR reviews are a workflow reference only.

## D-0107 · decision · 2026-11-27 16:56

- **Stage:** 2
- **Title:** Final grill R2: only the author applies, after a current approval from another approver
- **Decision:** Only the proposal's author may apply (commit) it, and only with a current approval from an approver who is not the author (owner's choice A, 2026-11-27). A non-author's commit returns 403; an author's commit without a current approval returns 409. The approver role becomes the review permission. Proposal p3 section 7 ('Only group approvers can commit a READY scenario') is reread as 'every commit needs an approver's approval'; the ADR and report explain the deviation. DoD 4's member 403 moves to approving and to applying another person's proposal; the race script adds an approval in setup and the author sends the competing commits.
- **Reason:** Owner's convention that the author performs the final apply. GitHub's default lets any Write role merge (Repository roles docs) and offers opt-in guards (most recent push approved by someone else; dismiss stale approvals), so this is a stricter team policy encoded in the service. ENG; closest course idea CR-26 (Ch. 8 8.5 p7 item check in the service); gap CR-75. Requires recording the proposal author (migration 003).

## D-0108 · decision · 2026-11-27 16:58

- **Stage:** 2
- **Title:** Final grill R3: request changes is a blocking review with no edit
- **Decision:** Request changes is a review that needs a short reason and blocks commit; it adds no proposal state and no edit operation (owner's choice A, 2026-11-27). Each approver's latest review counts; commit needs at least one current approval and no outstanding change request. The author may refresh the analysis; if the terms are wrong, the author drafts a new proposal and the old one stays a blocked DRAFT (a limitation for the report).
- **Reason:** Proposal terms stay immutable (GLOSSARY, ADR-0006). Mirrors GitHub, where a change request blocks merging under a rule until the same reviewer approves or a write-access user dismisses it (approving docs). ENG; gap CR-75.

## D-0109 · decision · 2026-11-27 17:02

- **Stage:** 2
- **Title:** Final grill R4: an approval attaches to the proposal and survives new scenarios
- **Decision:** An approval attaches to the proposal, not to a scenario or portfolio version, and keeps counting across new scenarios and portfolio changes (owner's choice B, 2026-11-27). Commit still needs a READY scenario at the current portfolio version (ADR-0006, unchanged), so a stale author refreshes the analysis and commits without a new review. A change request stays in force until that approver reviews again. Known consequence for the report: the author may commit numbers the reviewer did not see.
- **Reason:** Matches GitHub's default, where approvals survive new pushes unless the opt-in stale-dismissal setting is on (About protected branches docs). Assistant suggested A (approval bound to one READY scenario); owner chose B. ENG; gap CR-75.

## D-0110 · decision · 2026-11-27 17:05

- **Stage:** 2
- **Title:** Final grill R4a: reviewing needs a READY scenario
- **Decision:** Approving and requesting changes both need at least one READY scenario on the proposal; otherwise 409 SCENARIO_NOT_READY (owner's choice A, 2026-11-27). The workspace unlocks the review actions once a READY analysis is shown.
- **Reason:** Keeps CP-33's order (compare current and proposed risk, then commit) now that approvals attach to the proposal (D-0109) and analysis becomes asynchronous. Assistant suggested C (request changes allowed at any time); owner chose A. ENG; gap CR-75.

## D-0111 · decision · 2026-11-27 17:06

- **Stage:** 2
- **Title:** ADR-0007: review proposals before the author commits them
- **Decision:** ADR-0007 records the final-phase review workflow (D-0106 to D-0110).
- **Reason:** Hard to reverse, surprising against proposal p3 section 7, and the result of a real trade-off.
- **ADR:** 0007

## D-0112 · decision · 2026-11-27 17:12

- **Stage:** 2
- **Title:** Final grill R4b: only the author may replay a commit key
- **Decision:** Commit replay follows the commit rule: only the proposal's author, still a member of the group, may replay a key; anyone else gets 403 (owner's choice A, 2026-11-27). The stored outcome returns unchanged, including a stored 409. ADR-0007 supersedes the ADR-0005 sentence 'any current approver in the group may replay the same request'; ADR-0005 is not edited. The DoD 3 replay test and the workspace replay button run as the author.
- **Reason:** A replay is the same request again, so it passes the same authorization; ADR-0005 rechecks current authorization for that reason. Raised as a question because it conflicts with accepted ADR-0005.
- **ADR:** 0007

## D-0113 · decision · 2026-11-27 17:15

- **Stage:** 2
- **Title:** Final grill R5: add an awaiting-my-review queue
- **Decision:** The workspace adds an 'awaiting my review' queue (owner's choice C, 2026-11-27), on top of one proposal sheet with a Reviews panel and the author's Apply step. The queue needs a proposal-list operation, a second scope expansion beyond R1 that supersedes spec #21's exclusion of proposal-list operations. Its shape is settled by R5a.
- **Reason:** Owner wants the most realistic reviewer experience. Assistant suggested A (shared sheet, open by ID, no list operation); owner chose C. Course basis for a filtered collection: Ch. 2 2.2 p4 and 2.7 p16 (CR-76).

## D-0114 · decision · 2026-11-27 17:18

- **Stage:** 2
- **Title:** Final grill R5a: one filtered proposal collection behind the queue
- **Decision:** The queue uses one additive operation, GET /groups/{g}/proposals, with optional filters awaiting=me and author=me, returning an object {"proposals": [...]} of summaries (terms, state, author, latest scenario status, review status) (owner's choice A, 2026-11-27). Any member may call it; outsiders get 404. awaiting=me means: DRAFT, at least one READY scenario, the caller is an approver who is not the author, and the caller's latest review is not an approval. The service owns that rule.
- **Reason:** Course pattern for a collection viewed through a predicate and a wrapped list (Ch. 2 2.2 p4, 2.7 p16; CR-76 TAUGHT). Serves both the approver's queue and the author's own list; keeps the who-may-review rule in the service (CP-02).
- **ADR:** 0007

## D-0115 · decision · 2026-11-27 17:24

- **Stage:** 2
- **Title:** Final grill Q1 (prep Q6): same-repo Flask provider with header-triggered failures
- **Decision:** The mock price provider is a small Flask app in the same repository, run as its own Compose service with its own port and fixture copy, never called inside a database transaction; demo failures are triggered by request headers, following the course's payment_provider.py knobs (owner's choice A, 2026-11-27). How the headers reach the provider when the worker is the caller is settled by Q1a.
- **Reason:** Closest to the course reference (CR-49 TAUGHT: Ch. 9 9.1 p1, <Ref>/chapter9/payment_provider.py L17-52 X-Demo-Fail / X-Demo-Slow). Assistant suggested B (provider-side failure mode); owner chose A. CP-05, CP-30, CP-33.

## D-0116 · decision · 2026-11-27 17:37

- **Stage:** 2
- **Title:** Final grill Q1 revisited: provider failures armed through a control endpoint
- **Decision:** Supersedes the header part of D-0115 (owner's choice A, 2026-11-27). Demo and test failures are armed on the mock provider through POST /_control {mode, times, key?}: modes timeout, 503 and misaligned dates; key optional, so 'the next N calls' works for the live demo and a specific job key works in tests. State is in memory. The provider sits on the internal Compose network with no host port; a control token from the environment is optional (spec stage). The API and worker carry no demo input, so Q1a is withdrawn. The rest of D-0115 stands: same-repo Flask app, own Compose service, port and fixture copy, never called inside a transaction.
- **Reason:** Keeps test controls out of the real path (CP-14) and puts the outage in the service ClearFolio does not own (CR-49, Ch. 9 9.1 p1); scripts fail-twice-then-succeed (CP-28), always-fail (CP-28) and one-job-fails-while-another-succeeds (CP-29) without restarts. EXT on top of CR-49: the course triggers failures with headers forwarded by its worker (<Ref>/chapter9/worker.py L19-23, demo.py L40-55). Matches the pattern proposed in the A3 grill, so one pattern is defended in both.

## D-0117 · decision · 2026-11-27 18:08

- **Stage:** 2
- **Title:** Final grill Q1b: metered provider calls under a data plan
- **Decision:** The worker's price call is metered against the company's data-plan quota at the mock provider (owner's choice 1 of the ranking, 2026-11-27). The idempotency key, derived from the scenario id, means a retried call is never metered twice; an exhausted quota is a 402 decline, terminal, so the job goes FAILED. Caveat from the owner: the compensation case must be one that really happens; the credit-back-for-bad-data form is replaced by whatever Q1c settles. Usage is the company's cost, never the group's portfolio ledger (CP-29).
- **Reason:** Real market-data plans meter calls against monthly or daily quotas with overage (Marketstack, EODHD pricing pages, 2026-11-27); ClearFolio's 61 closes are historical end-of-day data. Gives CP-07's key a real effect, a decline demo (outline p5), and a path to CP-08 compensation (outline section 2 p1). EXT on CR-52, CR-54, CR-55. Alternatives ranked: read-only with an API key, a group data-plan purchase by card, a purchase at commit.

## D-0118 · decision · 2026-11-27 18:10

- **Stage:** 2
- **Title:** Final grill Q1c: authorize on fetch, capture on READY, void when a later step fails
- **Decision:** The provider's snapshot call places a usage hold against the data plan and returns the prices; the worker captures the hold when the scenario reaches READY and voids it when a later step fails (misaligned or missing dates, the proposal committed meanwhile, or retries exhausted after the fetch). Capture and void are keyed calls (capture-{scenarioId}, void-{scenarioId}). The provider releases an uncaptured hold when it expires, so a dead worker never leaves the company billed. Void is ClearFolio's compensation for CP-08 (owner's choice A, 2026-11-27). Failure handling for capture and void belongs to Q2 to Q5.
- **Reason:** Authorize-then-capture-or-cancel is everyday practice (Stripe holds docs: holds are captured, cancelled, or released on expiry); delivered work is rarely refunded (OpenRouter docs) and failed calls are often simply unbilled (AssemblyAI, happi). Course fit: Ch. 9 hold confirmed or released (9.1 pp1-2), compensation as a forward action (9.4 pp6-7, CR-55), expiry by rule not sweep (9.5 p7, CR-58). EXT.

## D-0119 · decision · 2026-11-27 18:10

- **Stage:** 2
- **Title:** ADR-0008: metered mock price provider with usage holds
- **Decision:** ADR-0008 records the provider design (D-0115 to D-0118).
- **Reason:** Hard to reverse, surprising against the course's header-driven charge provider, and the result of a ranked trade-off.
- **ADR:** 0008

## D-0120 · decision · 2026-11-29 16:02

- **Stage:** 2
- **Title:** Final grill Q2: one outbox table, lock held for one attempt, display-only RUNNING
- **Decision:** Owner's choice A (2026-11-29), the A3 outbox design (A3 ADR 0007, D-0013) adapted. One outbox table with a kind column (kind = analyze) and UNIQUE(kind, scenario_id). The worker claims a pending row with FOR UPDATE SKIP LOCKED and holds the lock for one attempt (snapshot, then capture or void), writing the outcome and committing in that transaction. On a temporary failure it records attempts and next_attempt_at, commits and releases, so no lock is held through a backoff wait. Right after claiming, the worker commits RUNNING on the scenario in a separate short statement, for display only; correctness rests on the outbox lock. A crash rolls the attempt back to pending; the scenario reads RUNNING until a worker reclaims it. Capture or void that keeps failing becomes a dead-letter record on the outbox row. Only the outbox row is locked, never the scenario, portfolio or proposal rows during the provider call. ADR to follow once crash recovery, transitions and retry bounds are settled.
- **Reason:** Fixes the early-commit flaw in the course worker (CR-59, <Ref>/chapter9/worker.py L95-99) and keeps pending work durable across a crash (CR-50, Ch. 9 9.2 p4). RUNNING has no course analogue (CR-51, gap CR-72), so its display write is EXT; the one-attempt lock follows the course's entry_bump leaving a row pending. One design defended in both projects. CP-25, CP-26, CP-28. Rejected: lease with calls outside a transaction; scenario row as the queue (misses CP-25's job and outbox event).

## D-0121 · decision · 2026-11-29 16:12

- **Stage:** 2
- **Title:** Final grill Q3: recovering a stuck or reclaimed job
- **Decision:** Owner's choice A (2026-11-29). The worker's database session sets idle_in_transaction_session_timeout above the provider HTTP timeout times three calls (for example 2 s and 10 s), so a hung worker's session is ended, its lock released and its attempt rolled back. An expired usage hold found on reclaim is terminal: the job voids nothing and the scenario goes FAILED with HOLD_EXPIRED; the member requests a fresh scenario. On SIGTERM the worker abandons the attempt, which rolls back. The restart script shows a kill mid-attempt ending in READY.
- **Reason:** Closes gap CR-72 under D-0120. The timeout is ENG (PostgreSQL runtime-config-client docs); the expiry rule is EXT on CR-50 (pending survives a crash, Ch. 9 9.2 p4) and CR-58 (expiry by rule, 9.5 p7). Keeps one key per scenario for CP-07; FAILED then request again matches CP-28. Rejected: re-hold under a fresh key; HTTP timeout only.

## D-0122 · decision · 2026-11-29 16:17

- **Stage:** 2
- **Title:** Final grill Q4: scenario transitions; RUNNING between retries
- **Decision:** Owner's choice A (2026-11-29). QUEUED to RUNNING on claim; RUNNING to READY when the result commits and the hold is captured; RUNNING to FAILED on a terminal error (402 decline, misaligned dates, HOLD_EXPIRED, proposal committed meanwhile, retries exhausted), voiding any hold. READY and FAILED are final; a FAILED scenario is never retried in place. Between retries and after a crash the scenario stays RUNNING; the worker records only attempts and next_attempt_at. The worker checks for a committed proposal before calling the provider, so that case takes no hold. portfolioVersion is the request-time version, so ADR-0006's commit check is unchanged. Commit on a QUEUED, RUNNING or FAILED scenario returns the existing 409 SCENARIO_NOT_READY; the contract's 'This version only produces READY' line is rewritten.
- **Reason:** RUNNING means picked up and not finished, consistent with D-0120's display commit; the CP-33 demo path never goes backwards. ENG: the course has no in-progress state (CR-51, gap CR-72). CP-26, CP-28, CP-29, CP-01. Rejected: back to QUEUED between retries; derived RUNNING.

## D-0123 · decision · 2026-11-29 16:24

- **Stage:** 2
- **Title:** Final grill Q5: feasibility stays synchronous on the API's fixture
- **Decision:** Owner's choice A (2026-11-29). The scenario request still checks feasibility at the API's local fixture valuation price and returns 409 before 202; it stores cash, holdings, portfolio version and the expected valuation date on the job. The worker computes only from those stored inputs plus the provider's prices; disagreement in dates or valuation price fails the scenario and voids the hold. Commit is unchanged: it re-checks feasibility and records the trade at the local fixture price. The API never calls the provider in a request path.
- **Reason:** Keeps the published 409 responses (CR-06) and ADR-0006 unchanged; CP-25, CP-29. The provider supplies history for analysis; the API decides feasibility and applies the trade from its own data. Rejected: commit at the scenario's saved price; feasibility in the worker.

## D-0124 · decision · 2026-11-29 16:29

- **Stage:** 2
- **Title:** Final grill Q6: strict date alignment against the job's stored window
- **Decision:** Owner's choice A (2026-11-29). The scenario request stores dateRange, fixtureVersion and observationCount on the job beside the valuation date; QUEUED and FAILED scenarios report these request-time values, so the Scenario schema's required fields stay required (no breaking change). Aligned means every security in the current and proposed holdings has exactly the stored 61 dates, strictly increasing, no duplicates, last date equal to the valuation date. The provider adapter checks shape (dates parse, prices are decimals); a pure domain function validate_aligned checks alignment before risk.calculate_risk. Misalignment is terminal: FAILED with MISALIGNED_DATES at once, hold voided, no retry.
- **Reason:** CP-27, CP-34, CP-35; gap CR-73 (authority proposal p3 section 6 and docs/risk-fixture-oracle.md). Layer split INTERP on CR-09 and CR-63; terminal reading INTERP on CR-54. Solves the prep finding that non-READY scenarios lacked required fields without loosening the contract (CR-06). Rejected: intersection with a floor; retry once; loosen the schema.

## D-0125 · decision · 2026-11-29 16:50

- **Stage:** 2
- **Title:** Final grill Q7: retry and compensation budgets with capture reconciliation
- **Decision:** Owner's choice: revised A with the owner's clarifications (2026-11-29). Processing budget: 3 committed attempts per job shared by snapshot and capture; base 0.5 s, factor 2, full jitter, cap 4 s, 2 s per-call timeout, all from the environment. Retried: timeouts, refused connections, 500/502/503/504. Terminal at once: 402, other 4xx, malformed body, misaligned dates. Capture intent: before sending capture the worker commits capture_requested_at and the computed result on the scenario's job record in a separate short statement (the D-0120 RUNNING-commit mechanism); if that write fails, capture is not sent. A reclaimed job with an intent goes straight to reconciliation and publishes only the stored result. Compensation budget: 3 further committed attempts for the reconciling void, which names the hold by the snapshot key and returns its final state: captured gives READY from the stored result; voided, expired or none gives FAILED (PROVIDER_UNAVAILABLE or the terminal reason). Void budget exhausted: scenario FAILED; outbox row dead-lettered as CAPTURE_UNRESOLVED (intent committed: ClearFolio may have been charged, ERROR, human reconciles with the provider's record) or VOID_UNRESOLVED (no intent: cannot be charged, quota reserved until expiry). Provider: capture, void and expiry are mutually exclusive atomic transitions of one hold (capture first: void returns captured; void first or expired: capture rejected), serialized in the provider's store. Documented limits: crashed attempts do not count toward the bound; expiry ends crash loops only for uncaptured holds; 30 s is an expected demo time, not a deadline (queue wait, poll interval, calculation and crash recovery add to it).
- **Reason:** CP-28 bounds provider failures, which always commit their increment; CP-08 compensation is the keyed void as a forward action (CR-55, Ch. 9 9.4 pp6-7); keys make replays safe (CR-52, 9.3 pp5-6); dead letter CR-56; expiry by rule CR-58 (9.5 p7); hold lifecycle 9.1 pp1-2. Calculation is deterministic from stored inputs and the keyed snapshot, but storing the result with the intent removes any dependence on the provider to rebuild it. No new endpoint or table; reuses D-0120 to D-0124 and the Assignment 3 shape. EXT on CR-70 and CR-54; ENG numbers.

## D-0126 · decision · 2026-11-29 17:02

- **Stage:** 2
- **Title:** Final grill Q8: CP-17 stability measure is the timeout with bounded retry and backoff
- **Decision:** Owner's choice A (2026-11-29). CP-17 is met by the provider-call timeout with bounded, jittered exponential retry and backoff already defined in D-0125. Defense framing: CP-17 is the mechanism; CP-28 is what the member sees when it is exhausted. A circuit breaker is named in the report as the next step, not built.
- **Reason:** CP-17 names 'a timeout with retry-and-backoff' word for word (outline section 2); no extra mechanism two days before the demo. EXT on CR-70 (<Ref>/chapter7/service.py L66-88). Rejected: circuit breaker (CR-69, per-process state, budget interplay); per-member rate limit (CR-68, guards our door, not the foreign call).

## D-0127 · decision · 2026-11-29 17:06

- **Stage:** 2
- **Title:** Final grill Q9: worker health by heartbeat file and Compose healthcheck
- **Decision:** Owner's choice B (2026-11-29). Each worker loop iteration touches a heartbeat file; the Compose healthcheck runs a one-line Python command that fails when the file is older than about 15 s. A database outage stops the loop and turns the worker unhealthy; a provider outage never does. No HTTP server in the worker. Queue monitoring is a possible future addition that solves a different problem. Assumption checked: CP-15 ('Liveness and readiness health checks', outline sections 2, 4, 7) does not require separate worker endpoints; the report says CP-15 is met by the API's /health/live and /health/ready and extended to the worker by the heartbeat.
- **Reason:** A background worker serves no requests, so a dedicated HTTP server is unnecessary (owner). Gap CR-74; provider kept out of health per CR-66 (Ch. 11 p10, INTERP). CP-14, CP-15, CP-30. ENG. Rejected: worker HTTP health port; API queue-health endpoint.

## D-0128 · decision · 2026-11-29 17:08

- **Stage:** 2
- **Title:** Final grill Q10: request id stored on the outbox row and carried to the provider
- **Decision:** Owner's choice A (2026-11-29). The API stores the request id on the outbox row; the worker restores it into its logging context per attempt and logs requestId, scenarioId and attempt on every line; it sends X-Request-ID to the provider, which logs it. Events: job.claimed, provider.call (operation, status, durationMs), job.ready, job.failed (reason), job.dead_letter (reason, ERROR). No subject, token or header values in any log; a test checks worker and provider logs for them.
- **Reason:** CP-16, CP-31. INTERP on CR-61 (course carries the id within one process; book Ex. 10.6 p128 stores it on the outbox entry); event names ENG on CR-60, CR-62; no-secrets test per CR-31. Matches the milestone request log (clearfolio/routes/request_log.py L53-59), which logs no subject. Rejected: per-attempt id; scenario id only.

## D-0129 · decision · 2026-11-29 17:18

- **Stage:** 2
- **Title:** Final grill Q11: consumer-driven contract extension (failure object first, structured metric units)
- **Decision:** Owner's choice D-prime with the owner's refinements (2026-11-29). Primary CP-11 change: an optional failure object on FAILED scenarios, {code, message, recommendedAction}, demonstrated during the CP-28 failure demo. Consumer codes, never internal ones: PROVIDER_UNAVAILABLE (retries exhausted or hold expired) -> REQUEST_NEW_SCENARIO; PRICES_TEMPORARILY_UNAVAILABLE (402 plan exhausted) -> REQUEST_LATER with no waiting period promised; PRICE_DATA_INVALID (misaligned or malformed) -> NONE; PROPOSAL_ALREADY_COMMITTED -> NONE. Internal reasons (HOLD_EXPIRED, MISALIGNED_DATES, 402, dead letters) stay in logs and on the outbox row. code and recommendedAction are strings with documented known values, not closed enums; unknown values mean show the message with no action. A new scenario request goes through the normal feasibility and authorization checks. The frontend treats FAILED as terminal by status alone and stops polling, using failure only for what to show. CP-32: optional structured metricUnits on PortfolioView ({unit, period} per metric) that describe what a value represents; the frontend uses them for labels and to select its existing formatting, with today's strings as legacy fallback; no formatting engine. Implementation order: terminal FAILED and polling; failure codes and actions; metricUnits and fallback; derived labels; derived formatting. Fallback if time is short: E-prime (derived formatting deferred). Compatibility evidence is stated separately for the async lifecycle.
- **Reason:** Owner's goal: additions with a real consumer, not proposal-driven redundancy. The frontend today treats any non-READY result as pending (frontend/workspace.js L722-724) and hardcodes metric labels (L997) and formatters (L732-733). Open strings follow from additive evolution (CR-06, Ch. 3 3.7 pp7-8): new values in a closed response enum can break strict or generated clients. Correction of the assistant's earlier claim that the milestone conformance suite runs unchanged: tests/conformance.py L120-122 asserts 'First scenario poll must be READY', so the suite encodes the synchronous behaviour and must be relaxed to poll until terminal; the contract always listed all four statuses and a statusUrl, so a contract-following client is unaffected, but the change is behavioural and is documented as such (CR-32). Related: Error.code is a closed enum (contract L733-735), so ADR-0007's new codes and the non-author 403 are qualified the same way in the compatibility notes. TAUGHT additive change CR-06; REQ CP-11, CP-32; ENG shapes.

## D-0130 · decision · 2026-11-29 17:25

- **Stage:** 2
- **Title:** Final grill Q12: idempotency keys on scenarios, drafts and reviews through one helper
- **Decision:** Owner's choice C-prime (2026-11-29). Optional Idempotency-Key headers on POST scenarios, POST proposals (drafts) and the review POST, alongside the required key on commit, all through one shared keyed-command helper extracted from _commit_once. idempotency_outcomes gains a subject column (in the final-phase migration) and a key replays only for the member who bound it; save_outcome takes the response status (202 for scenarios). The workspace frontend sends keys; headers stay optional so milestone clients keep working. No fallback to fewer operations is planned: if time runs short, missing coverage is reported as an implementation gap, not a weaker design.
- **Reason:** Outline section 2 (p1): 'State-changing operations that a client may safely retry (idempotency keys)', with no cost exception; drafts and reviews are state-changing and retryable. Scenario requests now take and capture a usage hold, so a duplicate bills the data plan twice; duplicate drafts load reviewers' queues; a delayed review retry can overturn a later change request under the latest-review rule (owner). The store is already generic (migration 002 L27-39); changes: status parameter (clearfolio/db/proposals.py L87-91), shared helper (clearfolio/services/proposals.py L120-150), subject binding consistent with ADR-0007's author-only commit replay. TAUGHT CR-04, CR-10 (Ch. 3 3.3 p3); EXT subject binding. Assistant's earlier claim that reviews are naturally idempotent withdrawn.

## D-0131 · decision · 2026-11-29 17:27

- **Stage:** 2
- **Title:** Final grill Q13: worker authenticates to the provider with an account API key
- **Decision:** Owner's choice A (2026-11-29). The worker sends X-Api-Key with a static account key from the Compose environment (never in code); the provider returns 401 without it; one key is one data plan. The control endpoint takes a separate optional token (D-0116). The job stores the requesting member's subject for audit; the provider never receives it, and the worker never sees or logs the member's bearer token.
- **Reason:** Under D-0117 the provider meters ClearFolio's data plan; market-data vendors identify the paying account by API key (Marketstack, EODHD pricing pages cited for Q1b). Config from the environment (CR-64, TAUGHT); INTERP on CR-31 (Ch. 11 Ex. 11.1(c)); CP-04, CP-05, CP-31. ENG header name. Rejected: no credential; worker service token.

## D-0132 · decision · 2026-11-29 17:30

- **Stage:** 2
- **Title:** Final grill W1: provider health by one GET /health route
- **Decision:** Owner's choice A (2026-11-29). The mock provider exposes GET /health returning 200 without auth; the Compose healthcheck curls it and the worker uses depends_on condition service_healthy. The provider stays out of the API's readiness (CR-66). Assumptions checked: CP-15 ('liveness/readiness health checks', outline section 2 p2) does not require separate endpoints per process; the provider has no external dependency. If the spec gives the provider a durable hold store, /health also checks that store.
- **Reason:** Closes the CP-15 row's remaining provider item with the smallest change and gives the worker a clean start order (CP-30). Separate live and ready routes would return the same thing for a dependency-free mock (owner). ENG; INTERP CR-66. Rejected: separate routes; no health check.

## D-0133 · decision · 2026-11-29 17:33

- **Stage:** 2
- **Title:** Final grill W2: three slides; hardest problem is paying only for usable data across crashes
- **Decision:** Owner's choice A with a refined framing (2026-11-29). Slides: product (users and review roles: member drafts, another approver reviews, author applies); architecture (routes, services, data; job and outbox in one transaction; worker, provider adapter, mock provider; usage-hold lifecycle and request-id path); hardest problem (paying only for usable price data across crashes: one-attempt lock, capture intent before capture, reconciling void, two dead-letter cases). The hardest-problem slide shows only what is implemented and verified, each claim tied to the demo step or test that shows it; accepted but unverified parts are labelled as design or limitations. The shared-cash concurrency guarantee stays as the live race-script demo step. Supersedes the milestone 'No slides' line in the stage plan for the final demo.
- **Reason:** Outline section 6.3 (p5): two or three slides on the product, its architecture and the hardest problem (CP-23, CR-47). The reconciliation problem represents the final phase's architectural progression; the concurrency demo keeps concrete evidence of an existing guarantee (owner). Claiming only verified behaviour keeps the defense honest (outline section 8, CP-24). Rejected: concurrency as the hardest problem; two slides.

## D-0134 · decision · 2026-11-29 17:39

- **Stage:** 2
- **Title:** Final grill W3: evidence-driven demo run sheet
- **Decision:** Owner's choice D-prime (2026-11-29), refined from the owner's option D. Run sheet (targets until rehearsal): slides 2 min; startup on prebuilt images with docker compose up -d --wait and compose ps (30 s); happy path with the provider delay mode so QUEUED, RUNNING and READY are observable, plus a scenario replay with the same key showing one job and one provider snapshot (2 min); review, the non-author 403 and apply (2 min); fail twice then succeed, then capture failing persistently while the snapshot succeeds, so the capture intent, the reconciling void and FAILED with the Request new scenario panel are shown (2 min); race script (1 min); scripts/demo_crash.py (kill the worker after the capture intent commits, restart, capture replays as captured, READY with one usage charge), or a forged-token 401 if the crash script is unreliable in rehearsal, keeping its recorded output (1 min); buffer 30 s. The provider control endpoint gains delay (below the call timeout) and operation (snapshot, capture or void) fields; extends D-0116, no new endpoint. The named attack for CP-04 and CP-22f is broken object-level authorization (non-author 403, cross-group 404). Fallback: a running environment and recordings.
- **Reason:** Outline section 6.3 (p5) needs one security measure ('a rejected forged token or an unauthorized request refused'), so the 403 suffices; the remaining time goes to live evidence for the final phase's distinctive guarantees (scenario idempotency, compensation, crash recovery, capture reconciliation), as the hardest-problem slide must claim only verified behaviour (D-0133). Owner's corrections: always-503 on the snapshot places no hold to void; commit replay is milestone work; RUNNING needs a controlled delay; startup needs prebuilt images. CP-03, CP-04, CP-07, CP-08, CP-09, CP-11, CP-17, CP-23, CP-26, CP-28.

## D-0135 · decision · 2026-11-29 17:39

- **Stage:** 2
- **Title:** ADR-0009 and ADR-0010: outbox worker with capture reconciliation; keys on every POST
- **Decision:** ADR-0009 records the outbox, worker, retry and compensation design (D-0120 to D-0125). ADR-0010 records idempotency keys on every state-changing POST (D-0130). ADR-0008 updated for the control endpoint's operation and delay fields (D-0134). GLOSSARY: Idempotency key widened; Outbox, Dead letter and Scenario failure added.
- **Reason:** Hard to reverse and surprising against the course reference (early-commit worker, commit-only keys).
- **ADR:** 0009

## D-0136 · decision · 2026-11-29 18:21

- **Stage:** 2
- **Title:** Final grill amendment B1: capture intent on the scenario row; resume capture on reclaim
- **Decision:** Owner's choice A with the owner's four constraints (2026-11-29); amends D-0125 and D-0134. The capture intent (stored result and timestamp) is written to scenarios.capture_intent, a new JSONB column the API never reads, by the worker's second connection in a short transaction that commits before capture is sent; the attempt transaction never writes the scenario row before its final write, so nothing blocks behind the outbox lock (results cannot hold it early: CHECK status READY iff results not null, migration 002). The intent is immutable: written only WHERE capture_intent IS NULL AND status = 'RUNNING'; a recovering worker reuses the stored result and never overwrites it. On reclaim the worker routes by committed state: terminal scenario -> no normal processing, close the outbox row; intent with processing attempts remaining -> resume capture under capture-{id}; processing budget exhausted -> resume compensation; restarts never reset a budget. Stale workers: every scenario write is conditional (status = 'RUNNING', intent IS NULL for the intent); a worker whose attempt transaction was terminated (idle_in_transaction_session_timeout) abandons processing when it detects the dead connection; provider atomicity and keys cover requests already in flight. Worker connections stay at READ COMMITTED. Crash outcomes: intent committed but capture never reached the provider -> capture sent on reclaim -> READY, one charge (FAILED, zero charges, if the hold expired); provider captured but local READY lost -> capture replays captured -> READY from the stored result, one charge; provider unreachable through both budgets -> FAILED, CAPTURE_UNRESOLVED. The provider's delay applies after it commits its effect and before it responds. demo_crash.py uses the after-capture point with a longer call and session timeout from the environment and asserts: before the kill, the provider shows the capture and the scenario is not READY; after restart, READY with the stored result, exactly one provider charge, outbox entry completed. Limitation: with in-memory provider state this shows worker crash recovery, not a simultaneous provider crash.
- **Reason:** Owner's review finding 1: intent and capture are different crash points, and a second connection cannot update the locked outbox row. Determinism of the stored result, conditional writes and provider idempotency together fence a stale worker without a claim token. Ch. 9 9.3 pp5-6 (CR-52), 9.4 pp6-7 (CR-55); gap CR-72.

## D-0137 · decision · 2026-11-29 18:29

- **Stage:** 2
- **Title:** Final grill amendment B2: proposal-row lock for proposal state; portfolio lock for cash
- **Decision:** Owner's choice B (2026-11-29). Lock the smallest resource that protects each invariant: the portfolio row protects cash and holdings; the proposal row protects proposal state and review decisions. Apply takes the portfolio row FOR UPDATE, then the proposal row FOR UPDATE (fixed order), then rechecks state. A review takes only the proposal row FOR UPDATE and rechecks: a change request accepted first makes apply return 409; an apply accepted first makes later reviews return 409 PROPOSAL_ALREADY_COMMITTED. The worker's intent transaction takes the proposal row FOR SHARE (waiting for any in-progress commit), then reads its state: already COMMITTED -> no intent, void, FAILED PROPOSAL_ALREADY_COMMITTED, zero charges; still DRAFT -> write and commit the intent, after which capture wins and the scenario is published READY with one charge even if a commit lands later. The pre-fetch check stays as a saving only. No path takes the proposal lock before the portfolio lock, so no deadlock. D-0109 unchanged: approvals survive refreshed analysis. Reviews of different proposals in one group run in parallel.
- **Reason:** Owner: ClearFolio is now collaborative and multi-user; distinct invariants deserve distinct locks, and a fixed two-lock order is worth the concurrency. Pessimistic row locks TAUGHT (CR-17, Ch. 7 7.1.3-7.1.4 pp6-11); lock ordering and the share-lock check ENG/EXT. Extends ADR-0003. Rejected: portfolio lock for reviews (assistant's suggestion A); publishing FAILED after a capture.

## D-0138 · decision · 2026-11-29 18:33

- **Stage:** 2
- **Title:** Final grill amendment B3: data-preserving migration with ownership restrictions for legacy records
- **Decision:** Owner's choice A with the owner's four refinements (2026-11-29). The final-phase migration adds proposals.author_subject and idempotency_outcomes.subject as nullable columns; milestone rows stay NULL because ownership cannot be established after the fact. Committed proposals and ledger rows are unchanged and readable; a proposal shows author null, documented as unknown (created before reviews). Legacy drafts stay readable; a scenario request, review or apply on one returns 409 PROPOSAL_AUTHOR_UNKNOWN ('draft a new proposal'), and they never appear in awaiting=me. A legacy stored outcome (no subject) replays as 409 IDEMPOTENCY_KEY_REUSED, the same response as one member sending another member's key; the refusal neither overwrites the stored outcome nor executes the operation again. New records always carry an authenticated subject: enforced by the application and acceptance tests, and in the database by a legacy flag set only by the migration with CHECK (legacy OR subject IS NOT NULL). The frontend marks legacy drafts ('Legacy draft, Author: Unknown, created before ownership tracking; cannot be analysed, reviewed or applied') and offers 'Create new draft from this proposal', which reuses the draft endpoint with the caller as author; no ownership-claiming mechanism. Acceptance case: a populated milestone database migrated to the new schema. Described as a data-preserving migration with intentional behavioural restrictions, not a fully backward-compatible upgrade; legacy replay rejection is a documented compatibility limitation.
- **Reason:** Owner's review finding 3. Preserves all history without unverifiable ownership assumptions; claiming would open new authorization questions (owner). Expand-phase nullable column TAUGHT (CR-29); ENG otherwise. The database flag is the assistant's enforcement suggestion for refinement B.

## D-0139 · decision · 2026-11-29 18:33

- **Stage:** 2
- **Title:** Owner's pre-spec review: non-blocking and deferred findings carried to the spec, tickets, rehearsal and report
- **Decision:** Recorded as the owner wrote them (2026-11-29). Non-blocking: (1) qualify compatibility: document the change from the milestone's approver-only commit and replay policy and the new codes in closed enums; demonstrate backward compatibility narrowly with an old consumer reading a response containing optional failure or metricUnits and a new consumer handling their absence; the relaxed polling test alone does not demonstrate it. (2) Bound the provider-restart guarantee: the spec states which provider records survive a restart (holds and keyed results versus in-memory controls) and what the worker-only crash demo proves; for CAPTURE_UNRESOLVED it names who checks the provider record, by which key (scenario-{id}), and how the resolution is recorded; a fresh scenario can incur a second charge while the first is unresolved. (3) Reproducible validation inputs: the job stores the immutable fixture version or the exact expected dates and the API's valuation price; tests include right count and end date with a wrong interior date, and matching dates with a different valuation price. (4) Protect provider controls: /_control is enabled only by an environment flag and then requires its own credential; the data-plan key confers no control permission. Deferred: spec and tickets write the contract before handlers and pin, per keyed POST, key scope, changed-body reuse, simultaneous duplicates and authorization before a stored response, including a delayed replay of an earlier approval after a change request that returns the original outcome without reinstating approval; implementation carries forward milestone evidence and, for concurrency, shows distinct valid commands with distinct keys competing for the same cash, the final balance and ledger, the reproduced race and why the lock prevents it; rehearsal uses fresh drafts for failure and crash steps, rehearses the corrected crash point and one small live code change with a focused verification command, and protects defense time; the report reserves space for three to five real AI examples (candidates: the D-0129 conformance claim, the D-0130 review replay) and the freeze checklist verifies report sections, README, OpenAPI, .gitignore, incremental history, grader access, Moodle URL and the exact final tag.
- **Reason:** Owner's pre-spec review, sections 2 and 3; outline sections 5 to 8 (pp3-6). These refine accepted decisions without reopening them.

## D-0140 · decision · 2026-11-29 18:57

- **Stage:** 2
- **Title:** Final-phase spec published as issue #31
- **Decision:** Published and verified the ClearFolio final-phase spec at https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/31. The issue includes 55 user stories and traces all 44 final CP requirements to accepted D/ADR decisions and verified CR evidence. The parent spec is outside the ready-for-agent queue.
- **Reason:** The owner confirmed live HTTP conformance and PostgreSQL as the primary seam, with the real provider process, pure date and valuation validation, provider hold unit tests, two-connection worker tests, populated upgrade, distinct-key shared-cash concurrency, consumer compatibility checks, and standalone worker crash and restart runs. The spec incorporates D-0136 to D-0139 and carries ADR-0007 to ADR-0010 into ticket planning.

## I-0087 · issue · 2026-11-29 19:07

- **Stage:** 2
- **Title:** Final spec #31 needs an explicit legacy Apply replay rule
- **Body:** D-0112 requires current author ownership before returning a commit replay. D-0138 preserves legacy proposals and outcomes with unknown ownership and specifies a generic key-reuse conflict for a legacy replay. Issue #31 review identified the missing precedence when a current group member presents a legacy key on the original legacy Apply target. Owner confirmation requested before changing the spec.

## D-0141 · decision · 2026-11-29 19:10

- **Stage:** 2
- **Title:** Final spec #31 review resolutions
- **Decision:** The worker commits the compensation phase and original failure reason before its first void and resumes void only after reclaim. The owner confirmed the narrow legacy Apply key exception from I-0087: a current group member with the key on its original visible legacy target gets a generic 409 IDEMPOTENCY_KEY_REUSED without a saved response, key change or effect; fresh legacy draft commands return 409 PROPOSAL_AUTHOR_UNKNOWN. The owner also confirmed a credentialed read-only lookup of the live hold and capture outcome, an operator finding on the PostgreSQL dead letter, and a durable unknown finding if the provider evidence disappeared. Preserve FAILED and show no retry action for unresolved capture, while a separate scenario can incur another charge.
- **Reason:** CP-04, CP-07, CP-08, CP-09, CP-26, CP-28 and CP-29. INTERP CR-26 and EXT CR-04 preserve current authority and group privacy for ordinary keyed replay. INTERP CR-53, CR-55 and CR-56 support checking a foreign effect and recording a human recovery step. D-0125 and D-0136 through D-0139 govern budgets, locking, preservation and compatibility.
- **ADR:** 0007, 0008, 0009

## D-0142 · decision · 2026-11-29 19:29

- **Stage:** 3
- **Title:** Publish the approved final-phase ClearFolio tickets
- **Decision:** Published GitHub issues #32–#44 as the 13 native sub-issues of spec #31. Verified 17 native blocking links, ready-for-agent on #32–#43, and ready-for-human on the owner’s freeze issue #44. The startable tickets are #32 (OpenAPI contract) and #34 (metered mock price provider). Each body includes scoped commit guidance and the approved sizing plan of 27 small commits across the phase before any review fixes.
- **Reason:** The owner approved the dependency order, scope and per-ticket commit sizing. The tickets carry the CP requirements, accepted ADR and D decisions, and verified CR evidence. D-0141 drives the compensation, replay and operator-recovery checks. CP-21 and the repository commit rules govern the meaningful small-commit history.

## I-0088 · issue · 2026-11-29 21:15

- **Stage:** 4
- **Title:** Ticket preflight process inspection required sandbox access
- **Body:** The initial ps -axo pid,command preflight was refused by the sandbox. A permitted read-only filtered process inspection succeeded; matches were the launcher for this Codex run, with no competing run-tickets or claude -p driver.
- **Ticket:** #32

## I-0089 · issue · 2026-11-29 21:15

- **Stage:** 4
- **Title:** Sandbox blocks baseline database and browser tests
- **Body:** Initial python3 -m pytest in the sandbox finished with 373 passed, 13 failed and 290 errors, zero skips: local PostgreSQL access and Chromium process launch were denied. Re-run the unchanged suite with host access to exercise the real Compose database and browser; do not add skips or weaken assertions.
- **Ticket:** #32

## I-0090 · issue · 2026-11-29 21:20

- **Stage:** 4
- **Title:** Compose database has no host port and API is stopped
- **Body:** Host-access baseline finished with 373 passed, 14 failed and 289 errors, zero skips: PostgreSQL refused 127.0.0.1:5432. docker compose ps showed only a healthy db with 5432/tcp but no published host port; API was not running. Reconcile the existing Compose services with docker compose up -d --wait, preserving the named volume, then rerun the real-database suite.
- **Ticket:** #32

## D-0143 · decision · 2026-11-29 21:23

- **Stage:** 4
- **Title:** Final candidate transport details #32
- **Decision:** ENG: Keep contracts/clearfolio-final-candidate.yaml standalone and unserved until each behavior and live conformance check lands together. Pin POST /groups/{g}/proposals/{p}/reviews, APPROVE and REQUEST_CHANGES, 200 Review, a nonblank 1–500-character supplied reason for change requests, author/reviewer subject strings, reviewStatus, collection summary fields, exact-byte member-bound group keys and the D-0141 legacy exception. Pin optional open-string failure details and scalar metric unit/period metadata without changing existing values.
- **Reason:** CP-01, CP-04, CP-09, CP-10, CP-11, CP-18, CP-26 and CP-32; ADR-0007 and ADR-0010 and D-0129/D-0139/D-0141. CR-01/CR-03 teach contract-first/live conformance; candidate staging is EXT to preserve deployed drift detection. A standalone reviewed candidate was chosen over prematurely changing the served milestone schema. These reversible transport choices let dependent handlers and consumers use one reviewed shape.

## I-0091 · issue · 2026-11-29 21:25

- **Stage:** 4
- **Title:** External review model configuration unavailable
- **Body:** Both codex exec review axes exited before reviewing because the configured gpt-6.2-sol review model is unavailable to this account. Re-run only the permitted review command with the launcher model gpt-6.1-sol as a per-command override; do not change global configuration or credentials.
- **Ticket:** #32

## I-0092 · issue · 2026-11-29 21:25

- **Stage:** 4
- **Title:** Default API port probe refused
- **Body:** A direct /openapi.yaml probe at the default 127.0.0.1:8000 was refused. Read the actual Compose published API port before retrying; the separate live conformance harness already passed with its disposable database and ephemeral HTTP port.
- **Ticket:** #32

## X-0056 · ai-correction · 2026-11-29 21:25

- **Stage:** 4
- **Ticket:** #32
- **Produced:** Candidate READY example reused a schema-test history with dates outside its metadata window, only two points for sixty observations, and premature rolling values.
- **Fault:** Shape validation alone accepted a semantically inconsistent illustrative fixture. Replaced it with all 61 prices-v1 dates and independently derived oracle history; added history-window/count/warm-up assertions.
- **Fix SHA:** da8df30
- **Found by:** review-agent

## X-0057 · ai-correction · 2026-11-29 21:25

- **Stage:** 4
- **Ticket:** #32
- **Produced:** The candidate BUY B receipt omitted the acquired B holding.
- **Fault:** A generic CommitResult test fixture was copied without reconciling it to the example trade. Receipt now matches proposed cash and A/B holdings, with an executable consistency assertion.
- **Fix SHA:** da8df30
- **Found by:** review-agent

## X-0058 · ai-correction · 2026-11-29 21:25

- **Stage:** 4
- **Ticket:** #32
- **Produced:** The four keyed-command examples reused one group-scoped key across different concrete requests.
- **Fault:** Individually shaped examples could imply a workflow that would conflict under the shared namespace. Give each intended command its own key while retaining identical bytes/outcomes within each retry pair.
- **Fix SHA:** da8df30
- **Found by:** review-agent

## X-0059 · ai-correction · 2026-11-29 21:25

- **Stage:** 4
- **Ticket:** #32
- **Produced:** Candidate review examples used g1-approver, which is not a seeded demo subject.
- **Fault:** The example identity was invented instead of using the documented seed. Replaced it with g1-approver1 throughout review responses and replay examples.
- **Fix SHA:** da8df30
- **Found by:** review-agent

## X-0060 · ai-correction · 2026-11-29 21:25

- **Stage:** 4
- **Ticket:** #32
- **Produced:** Candidate readiness prose still referred to both milestone migrations.
- **Fault:** Copied deployment prose did not allow the final ownership/outbox migration. Candidate now says all required migrations; served milestone behavior and schema remain unchanged.
- **Fix SHA:** da8df30
- **Found by:** review-agent

## X-0061 · ai-correction · 2026-11-29 21:25

- **Stage:** 4
- **Ticket:** #32
- **Produced:** The awaitingReview example reused an APPROVED summary without identifying a different eligible approver.
- **Fault:** The example was ambiguous about caller eligibility. Use an UNREVIEWED summary for the pending queue, retaining APPROVED in myProposals and the explicit latest-verdict filter rule.
- **Fix SHA:** da8df30
- **Found by:** review-agent

## I-0093 · issue · 2026-11-29 21:26

- **Stage:** 4
- **Title:** Review subprocess cannot reach GitHub
- **Body:** The spec review subprocess could not connect to api.github.com. It read the existing local ticket-publication body instead. The parent fetched issue #32 successfully and compared that fresh body with the reviewed publication file; the only difference was a trailing blank line, so all acceptance criteria reviewed were identical.
- **Ticket:** #32

## D-0144 · decision · 2026-11-29 21:26

- **Stage:** 4
- **Title:** Class alignment #32
- **Decision:** TAUGHT CR-01/CR-03: the candidate describes the interface before handlers and validates request/response/header examples; the deployed milestone contract still drives live HTTP conformance. EXT: candidate schemas and live checks will be promoted together as each behavior lands, per the pre-coding Class alignment comment. Review against START b3b431e2ef45183855d08d0a6a19d4b8cf11e465 and issue #32 passed both independent axes: Standards zero actionable findings, Spec zero actionable findings. Six self-review example/prose findings were fixed in the reviewed commit and recorded as X-0056 through X-0061.
- **Reason:** Chapter 2 section 2.8 pp18–19 and inspected <Ref>/chapter2/listing_2_3_conformance.py L12–17,L41 support the original pattern; reference-code provenance remains unverified and the notes corroborate it. No new course evidence or departures from ADR-0007/ADR-0010 or D-0129/D-0139/D-0141. The external spec reviewer used a cached publication body after a network failure; comparison with a fresh gh fetch confirmed identical criteria. Full committed-tree tests and clean-tree review remain publication gates.

## I-0094 · issue · 2026-11-29 21:33

- **Stage:** 4
- **Title:** Ticket 33 browser sandbox startup
- **Body:** Baseline pytest encountered Chromium MachPortRendezvous bootstrap permission denied in the sandbox. Process inventory also required an unsandboxed read; only this Codex launcher was present. Run the required browser and full-suite checks outside the sandbox with the same disposable PostgreSQL fixtures; no tests will be skipped.
- **Ticket:** #33

## I-0095 · issue · 2026-11-29 21:35

- **Stage:** 4
- **Title:** Ticket 33 Docker build sandbox
- **Body:** Baseline full suite: 680 passed, 1 failed, 25 errors, 0 skipped. Chromium startup was blocked by macOS bootstrap permissions; the Docker rehearsal also could not write buildx activity outside writable roots. Required checks will run unsandboxed with existing test isolation. A focused unsandboxed browser run passed all 3 tests.
- **Ticket:** #33

## X-0062 · ai-correction · 2026-11-29 23:16

- **Stage:** 4
- **Ticket:** #33
- **Produced:** The resumed ownership migration left readiness checking only milestone migrations 1 and 2.
- **Fault:** Self-review found that readiness could advertise an API whose required ownership columns were absent; a new missing-migration-3 check reproduced HTTP 200. The fix requires migration 3 and its regression now passes.
- **Fix SHA:** c50a0f1
- **Found by:** review-agent

## X-0063 · ai-correction · 2026-11-29 23:17

- **Stage:** 4
- **Ticket:** #33
- **Produced:** The populated-upgrade replay fixture used a placeholder old-hash for historical Apply keys.
- **Fault:** Self-review found that the legacy guard check could pass through ordinary hash mismatch without proving refusal of an exact old request. The fixture now hashes the real valid command bytes and exercises both identical and changed bodies on draft and committed targets.
- **Fix SHA:** 3c1e5f1
- **Found by:** review-agent

## I-0096 · issue · 2026-11-29 23:17

- **Stage:** 4
- **Title:** Correct X-0063 fix pointer
- **Body:** X-0063 correctly records the legacy replay fixture correction, but its Fix SHA was entered incorrectly. The actual fix commit is d6a10f0. Use d6a10f0 as X-0063's fix pointer; 3c1e5f1 is invalid for this run. This append-only correction preserves the journal history.
- **Ticket:** #33

## I-0097 · issue · 2026-11-29 23:21

- **Stage:** 4
- **Title:** Ticket 33 review model startup
- **Body:** Both read-only codex exec review axes could not start because the local default gpt-6.2-sol is unavailable to this ChatGPT account (HTTP 400 model_not_found). MCP sidecar transports were also unavailable to the nested processes; the review needs only local shell and the fetched issue body. Rerun the same axes with gpt-6.1-sol, matching the authorized launcher model, without changing persisted configuration.
- **Ticket:** #33

## D-0145 · decision · 2026-11-29 23:23

- **Stage:** 4
- **Title:** Class alignment #33
- **Decision:** TAUGHT CR-13 and CR-21: ordered migration 003 preserves populated milestone rows; the shared draft/Apply command helper claims keys and saves authorized outcomes in the same PostgreSQL service transaction. INTERP CR-04: method, concrete path and exact request bytes identify replay. EXT ADR-0007/ADR-0010: new authors and key owners are authenticated subjects, legacy rows are explicit, old Apply outcomes are never disclosed, and workspace Copy creates a separate owned draft. Independent Standards and Spec reviews against START 2c799fef29ab2f26aae4d8a0c594a2f3e7fdbef1 and issue #33 both reported zero actionable findings; self-review fixes are X-0062 and X-0063 (pointer corrected in I-0096).
- **Reason:** The pre-coding Class alignment comment remains applicable. Source checksum verification was clean; this run stays within existing CR-04/CR-13/CR-21, with reference-code provenance unverified and pinned prior work used only as a pattern source. No new course claim or ADR is needed. Readability and documentation passes retain the staged boundary: authored Apply still uses milestone approver permission, and async/review remain later slices. Live conformance covers 29 status/operation pairs with zero untested; full-suite and final clean-tree review remain push gates.

## I-0098 · issue · 2026-11-29 23:31

- **Stage:** 4
- **Title:** Process inspection sandbox restriction
- **Body:** The initial ps -axo pid,command check was denied by the sandbox. An approved read-only process check succeeded; the only caffeinate match belongs to this ticket run, with no Claude driver running.
- **Ticket:** #34

## I-0099 · issue · 2026-11-29 23:34

- **Stage:** 4
- **Title:** Chromium launch denied by sandbox
- **Body:** Baseline python3 -m pytest: 712 passed, 1 failed, 26 errors, zero skips. Browser launch failed with macOS bootstrap_check_in Permission denied; isolated reproduction confirmed the sandbox restriction. Run the complete suite with approved browser access rather than skipping browser tests.
- **Ticket:** #34

## D-0146 · decision · 2026-11-29 23:35

- **Stage:** 4
- **Title:** Provider HTTP lifecycle #34
- **Decision:** Implement ADR-0008 as an independent threaded Flask service: X-Api-Key business commands under scenario/capture/void keys, X-Inspection-Key read-only hold lookup, own packaged fixture copies, and atomic in-memory keyed outcomes. Expiry is enforced under the transition lock, including quota checks, without a sweep.
- **Reason:** CP-05/07/08/13/18; EXT CR-49/CR-52, inspected reference provider L1-73. Stable original responses and one terminal hold transition support lost replies and compensation while the provider remains independent of PostgreSQL. The in-memory provider restart limit is explicit.
- **ADR:** docs/adr/0008-metered-price-provider-with-usage-holds.md

## D-0147 · decision · 2026-11-29 23:40

- **Stage:** 4
- **Title:** Provider controls and delay semantics #34
- **Decision:** Controls are opt-in and use X-Control-Key independently of plan and inspection credentials. Validate the complete mode/count/key/operation/delay request before queueing a fault. Consume one matching control under the same lock as the keyed effect, then delay only the HTTP response outside that lock. Save malformed or misaligned snapshot responses with a normal usage hold for stable replay and void.
- **Reason:** CP-07/08/13/18 and ADR-0008; EXT CR-49/CR-52, D-0116/D-0134/D-0139. Provider-side controls keep demonstration inputs out of ClearFolio; post-effect delay reproduces lost replies and lets reconciling capture/void observe a single terminal state.

## I-0100 · issue · 2026-11-29 23:41

- **Stage:** 4
- **Title:** Review CLI default model unavailable
- **Body:** Both independent codex exec review commands exited before review because the CLI default gpt-6.2-sol is not supported by this ChatGPT account. The commands also reported unavailable optional MCP transport. Rerun the same read-only review prompts with gpt-6.1-sol, the model explicitly used to launch this ticket run; no repository or credential configuration is changed.
- **Ticket:** #34

## D-0148 · decision · 2026-11-29 23:43

- **Stage:** 4
- **Title:** Class alignment #34
- **Decision:** INTERP CR-49/CR-52: the independent provider owns its fixture and keyed effects. EXT ADR-0008: use an expiring usage hold with mutually exclusive capture/void/expiry rather than the reference direct charge, and require separate plan, inspection and enabled-control credentials. Delayed HTTP responses follow committed in-memory effects outside the lock. The pre-coding Pattern and Application remain accurate. Independent Spec and Standards reviews against START 7bf05c063ca6d7ac2331e9e172e79eb3ca70335e and issue #34 each found zero actionable findings; self-review found none requiring correction.
- **Reason:** CP-05/07/08/13/18, D-0116–D-0118/D-0134/D-0139/D-0141. Reopened original reference provider L1-73 before coding; provenance remains unverified, and no new course claim or ADR is needed. Readability and documentation passes confirm examples, internal deployment, credential isolation, stable replay and the provider restart limit. Test-first lifecycle and control runs failed before implementation. Final full suite: 807 passed, zero skipped, against real PostgreSQL with Chromium; container HTTP smoke: 8 passed; internal network health: 1 passed. Environment restrictions I-0098/I-0099 and review tool failure I-0100 were worked around without skipping tests or changing credentials.

## I-0101 · issue · 2026-11-29 23:48

- **Stage:** 4
- **Title:** Chromium sandbox prevents baseline browser launch
- **Body:** Baseline python3 -m pytest reached real PostgreSQL but browser setup failed with bootstrap_check_in Permission denied (1100). Focused browser reproduction confirms macOS sandbox restriction; rerun the full suite with approved unsandboxed execution, without skips.
- **Ticket:** #35

## D-0149 · decision · 2026-11-29 23:50

- **Stage:** 4
- **Title:** Async admission #35
- **Decision:** Implement ADR-0009 admission under the portfolio lock, storing exact dates, valuation prices, subject and request ID with one unique analyze outbox entry. Group-member-bound keyed 202 replay preserves response correlation and Location.
- **Reason:** CP-01/04/06/09/12/25/31; ENG extension of CR-50 and ADR-0010. Admission tests failed against synchronous behavior, then 28 admission, key and migration tests passed against PostgreSQL.

## D-0150 · decision · 2026-11-29 23:52

- **Stage:** 4
- **Title:** Worker attempts and validation #35
- **Decision:** Add one READ COMMITTED outbox claim per attempt, independent RUNNING display commit, pure saved-window and valuation validation, and bounded HTTP adapter with committed jitter scheduling.
- **Reason:** ADR-0009 and CP-17/26/27/28/34; EXT CR-51/54/70 and TAUGHT CR-63 test seams. Twelve new admission/validation/worker checks pass; 32 focused risk, layering and worker checks pass on PostgreSQL and the real provider process.

## D-0151 · decision · 2026-11-29 23:54

- **Stage:** 4
- **Title:** Immutable capture recovery #35
- **Decision:** Commit capture intent and result on a second connection under the proposal FOR SHARE draft recheck; capture and reclaim use capture-{id}. Probe attempt liveness before effects and condition READY on RUNNING plus the exact saved intent.
- **Reason:** ADR-0009, D-0136/D-0137; CP-03/07/26/29. Sixteen PostgreSQL/provider checks pass, including independently visible intent, provider capture followed by rollback, immutable recovery after proposal commitment, failed intent write, stale terminal write and explicit backend termination.

## D-0152 · decision · 2026-11-30 00:05

- **Stage:** 4
- **Title:** Durable compensation #35
- **Decision:** Implement committed compensation phase and original reason before void, separate three-attempt void budget, void-only reclaim, atomic terminal outcomes and durable dead letters with post-commit ERROR events. Wire the separate worker into Compose and the isolated demo and poll actual service statuses in the workspace.
- **Reason:** ADR-0009 and D-0141; CP-07/08/17/26/28/29. Test-first real-provider compensation failures now pass, including lost replies, decline, malformed data, expiry, both unresolved outcomes, independent processing and actual Chromium lifecycle polling. Documentation and readability passes completed; final full-suite and two-axis review remain closing gates.

## I-0102 · issue · 2026-11-30 00:06

- **Stage:** 4
- **Title:** External spec review model unavailable
- **Body:** codex exec review used the configured gpt-6.2-sol model, which the CLI account rejected with model_not_found before any review. Local tool streams also reported closed transport. No review pass is claimed; select an available CLI review model and rerun both axes read-only.
- **Ticket:** #35

## I-0103 · issue · 2026-11-30 00:08

- **Stage:** 4
- **Title:** Review subprocess database probe sandboxed
- **Body:** The independent spec reviewer attempted a local PostgreSQL liveness experiment, but its nested sandbox denied TCP access to 127.0.0.1:5432 (Operation not permitted). The parent process has already run the real PostgreSQL/provider checks and runs the full suite with approved unsandboxed execution. No test skip or review pass is inferred from that failed probe.
- **Ticket:** #35

## X-0064 · ai-correction · 2026-11-30 00:09

- **Stage:** 4
- **Ticket:** #35
- **Produced:** Worker run loop caught OperationalError and InterfaceError but let IdleInTransactionSessionTimeout terminate the process.
- **Fault:** The PostgreSQL idle-session exception inherits InternalError; backend termination coverage exercised only AdminShutdown, which inherits OperationalError.
- **Fix SHA:** c65a909f6dfe90ebe23e0bc61907d9bf033483cc
- **Found by:** review-agent

## I-0104 · issue · 2026-11-30 00:09

- **Stage:** 4
- **Title:** Review subprocess GitHub API unavailable
- **Body:** The independent standards reviewer could not verify the existing Class alignment comment because its nested environment could not reach api.github.com. The parent process posted the required comment before coding and will verify it directly; source checksum verification and local standards review completed successfully.
- **Ticket:** #35

## D-0153 · decision · 2026-11-30 00:13

- **Stage:** 4
- **Title:** Class alignment #35
- **Decision:** Matches CR-50/CR-51 local state plus outbox commits and paired terminal writes, CR-54 temporary versus terminal failures and compensation, CR-63 pure domain checks, and the bounded jitter shape in CR-70. ADR-0009 and D-0136/D-0137/D-0141 deliberately extend those patterns with visible RUNNING, immutable capture intent and separately committed processing/void budgets. Both final review axes against d689931b447586158a91ac7dd08d0b57cfba8e10 have no remaining findings; the single spec finding is fixed and journaled as X-0064.
- **Reason:** CP-01/03/07/08/17/25/26/27/28/29/31/34/35. Original reference code and notes were opened before coding, with provenance caveats retained; no new evidence row or ADR is needed. The pre-coding Class alignment comment was directly verified. Test-first admission, validation, capture, compensation and idle-timeout regressions failed before their implementations; readability and documentation passes are complete. Preserve the reviewed correction SHA with a separate closing validation record.

## D-0154 · decision · 2026-11-30 00:14

- **Stage:** 4
- **Title:** Final validation #35
- **Decision:** All acceptance areas pass on the reviewed implementation: full python3 -m pytest reports 850 passed, zero failed and zero skipped in 225.89 seconds against real PostgreSQL, provider processes, Chromium and isolated Docker demo projects. Live HTTP conformance has 29 exercised cases, 13 named in-process exemptions and zero untested cases. Both final review axes against START have no remaining findings, and git diff --check passes.
- **Reason:** The single review defect is fixed in c65a909f6dfe90ebe23e0bc61907d9bf033483cc and recorded by X-0064. The supporting validation record preserves the complete changed-path list, command evidence and limits. No standalone database restart was run because it would restart the owners active database; the issue explicitly defers standalone worker crash proof and final Apply ordering.

## I-0105 · issue · 2026-11-30 00:20

- **Stage:** 4
- **Title:** Sandbox blocks browser validation
- **Body:** Initial python3 -m pytest and focused browser validation could not launch Chromium: MachPortRendezvousServer bootstrap_check_in permission denied. The process inventory was also denied in the sandbox; the permitted read-only check found only this run wrapper, no competing driver. Rerun validation outside the sandbox; no tests are skipped.
- **Ticket:** #36

## D-0155 · decision · 2026-11-30 04:19

- **Stage:** 4
- **Title:** Scenario failure consumer checks #36
- **Decision:** CP-01/CP-10/CP-20/CP-28/CP-29: optional failure is restricted to FAILED by the served schema and read path. The workspace stops polling by terminal status, shows supplied text for unknown vocabulary, and offers a fresh-key request only for the supported PROVIDER_UNAVAILABLE/REQUEST_NEW_SCENARIO pair. Existing real-provider reconciliation tests now check all public code/action mappings and an additive-tolerant milestone reader.
- **Reason:** CR-06/CR-33 and ADR-0009 qualify compatibility by actual consumer dependencies. The resumed tests first failed on schema and action behavior; Chromium runs outside the sandbox resolve the environment limit already recorded in I-0105. Reused the existing Class alignment comment and verified registered source hashes; reopened Chapter 3 section 3.7 pp7-8 and <Ref>/chapter10/consumer_contract.py L15-57. No new evidence claim or ADR is needed.

## X-0065 · ai-correction · 2026-11-30 04:25

- **Stage:** 4
- **Ticket:** #36
- **Produced:** The fresh-key retry browser test changed membership immediately after seeing terminal failure text.
- **Fault:** Self-review found the automatic follow-up proposal read could observe the removed membership first and clear the retry control, so the test could race the action it intended to verify. The test now waits for that read and the enabled retry button before changing membership.
- **Fix SHA:** 4cf15a0a93a663833a5174f1f70f5df81bea390b
- **Found by:** review-agent

## D-0156 · decision · 2026-11-30 04:25

- **Stage:** 4
- **Title:** Metric metadata and formatting fallback #36
- **Decision:** CP-01/CP-11/CP-20/CP-32: persist optional metricUnits on each newly computed PortfolioView, promote the matching served response schema, derive comparison and provenance labels independently per metric and side, and tolerate omitted or unknown metadata with legacy labels. The accepted E-prime fallback retains the existing money, decimal and percentage formatters; derived format selection is deferred.
- **Reason:** D-0129 and CR-06/CR-33 qualify the addition by consumer behavior. Test-first checks failed on missing metadata and labels before implementation. Old-reader equality checks use actual HTTP responses; real Chromium checks known, omitted, unknown and mixed saved metadata and unchanged exact values and rounding. No stored historical result is rewritten.

## I-0106 · issue · 2026-11-30 04:28

- **Stage:** 4
- **Title:** Review CLI default model unavailable
- **Body:** The first codex exec review invocation exited before reviewing: its configured gpt-6.2-sol default is not supported for this ChatGPT account (model_not_found). Rerun the authorized read-only review with gpt-6.1-sol, the model used by the ticket runner. No implementation or validation failure occurred.
- **Ticket:** #36

## I-0107 · issue · 2026-11-30 04:30

- **Stage:** 4
- **Title:** Spec reviewer cannot fetch issue
- **Body:** The read-only reviewer found no actionable code defects but could not verify the exact spec: its gh fetch failed and its connected GitHub reader returned 404. The parent run successfully fetched the exact issue #36 body with gh and saved it outside the repository; rerun the Spec axis using that local snapshot. The provisional review is not counted as a pass.
- **Ticket:** #36

## D-0157 · decision · 2026-11-30 04:33

- **Stage:** 4
- **Title:** Class alignment #36
- **Decision:** TAUGHT CR-06: response additions are compatible only for consumers that tolerate additional properties. INTERP CR-33: the recorded milestone reader and actual workspace capture consumer dependencies at the provider boundary. The implementation matches the pre-coding Class alignment comment: absent and independently unknown failure vocabulary is safe, terminal polling follows status, supported new requests use fresh keys, and optional metric metadata derives labels with legacy fallbacks.
- **Reason:** EXT additions and the ENG reader checks preserve ADR-0009 and D-0129/D-0139/D-0141. The accepted E-prime fallback defers derived format selection only. Registered source hashes were clean; Chapter 3 section 3.7 pp7-8 and <Ref>/chapter10/consumer_contract.py L15-57 were reopened. No new evidence claim or ADR was needed. After review against 6a943f761ae5aee4262d0d294238c18a8a284417, both independent Spec and Standards axes have zero actionable findings; the self-review timing correction is X-0065.

## D-0158 · decision · 2026-11-30 04:33

- **Stage:** 4
- **Title:** Final validation #36
- **Decision:** VERIFIED: python3 -m pytest passed 867 tests with zero failed and zero skipped in 246.73 seconds against real PostgreSQL, provider processes, Chromium and isolated Docker demo projects. The final python3 -m pytest tests/test_consumer_compatibility.py tests/test_metric_compatibility.py -q --tb=short passed 17 tests, zero skipped, in 25.36 seconds, including the synchronized retry test. python3 tests/run_conformance.py passed with exercised=29, exempt=13, untested=0. git diff --check and the complete START diff whitespace check passed.
- **Reason:** Test-first failures demonstrated the missing failure restriction/actions and missing metric metadata/labels. Readability and documentation passes are complete. Independent codex exec review Spec and Standards axes against START 6a943f761ae5aee4262d0d294238c18a8a284417 found no actionable issues after successful source access; the earlier provisional Spec verdict was not counted. X-0065 records the one fixed self-review finding. I-0105/I-0106/I-0107 record resolved environment failures. Two planned Conventional Commits retain a final Closes #36 line. Only the accepted metadata-driven format-selection deferral remains; no standalone container restart was needed for this consumer ticket.

## I-0108 · issue · 2026-11-30 04:39

- **Stage:** 4
- **Title:** Restricted process inspection
- **Body:** The activation ps command was denied by the execution sandbox. No other agent process was started during this run; continuing the explicitly authorized single-ticket main workflow.
- **Ticket:** #37

## I-0109 · issue · 2026-11-30 04:40

- **Stage:** 4
- **Title:** Chromium blocked by execution sandbox
- **Body:** Baseline pytest and the isolated workspace browser check failed at Chromium launch: MachPortRendezvous bootstrap_check_in Permission denied (1100). Database tests run against real PostgreSQL. Run browser and full-suite checks outside the execution sandbox; no tests are skipped.
- **Ticket:** #37

## D-0159 · decision · 2026-11-30 04:43

- **Stage:** 4
- **Title:** Proposal review command #37
- **Decision:** ENG: implement ADR-0007 and ADR-0010 with one current verdict per proposal and reviewer, proposal-only locking, authorization before replay, and saved 200 outcomes. VERIFIED: 151 focused review, proposal, contract, migration and readiness checks plus 20 live conformance and layering checks passed; Chromium workspace baseline passed 5 checks outside the sandbox.
- **Reason:** CR-26 places ownership in the service; the independent review workflow extends that principle. The reviewed candidate permits APPROVE without a reason, requires a bounded nonblank REQUEST_CHANGES reason, and preserves earlier saved outcomes without replacing later verdicts. Deployed Apply remains the existing behavior until its separate ticket.

## D-0160 · decision · 2026-11-30 04:57

- **Stage:** 4
- **Title:** Filtered proposal workspace #37
- **Decision:** ENG: expose the group proposal collection with intersecting author=me and awaiting=me predicates, server-side eligibility and latest review status. The workspace opens queued proposals and permits selecting an older saved READY comparison while showing the latest FAILED analysis; each review sends a fresh key and displays saved verdicts and reasons.
- **Reason:** CR-76 supplies the wrapped filtered collection shape and CR-26 the service ownership boundary. VERIFIED: full python3 -m pytest passed 897 tests with zero skips against real PostgreSQL, live HTTP, Chromium and the Docker demo rehearsal; python3 tests/run_conformance.py exercised 39 operation/status pairs with 17 named infrastructure exemptions and zero untested. Readability and documentation passes updated contract staging, migration counts, review usage and browser controls.

## I-0110 · issue · 2026-11-30 04:58

- **Stage:** 4
- **Title:** Review CLI configured model unavailable
- **Body:** Both permitted codex exec review axes failed before reviewing because the local CLI defaults to gpt-6.2-sol, which the account rejects as model_not_in_accessible_catalog. A local MCP transport also reported connection failures. Select an accessible cached model explicitly for the same read-only review commands; do not alter credentials or repository state.
- **Ticket:** #37

## X-0066 · ai-correction · 2026-11-30 05:01

- **Stage:** 4
- **Ticket:** #37
- **Produced:** A fresh review of a committed legacy proposal returned PROPOSAL_AUTHOR_UNKNOWN.
- **Fault:** The review command checked the null author before commitment, contrary to the pinned conflict precedence. Move commitment first under the proposal lock and cover the preserved committed target.
- **Fix SHA:** fcd109acf1e0c24d0eec740a1b7145faa9bb43b6
- **Found by:** review-agent

## X-0067 · ai-correction · 2026-11-30 05:02

- **Stage:** 4
- **Ticket:** #37
- **Produced:** A denied list refresh left a prior protected response in Request details, and a late successful read could refill those details.
- **Fault:** Access invalidation cleared the main views but omitted raw response details; generation guards ran after recording successful responses. Clear details on list denial and reject invalidated success responses before recording them. Chromium now removes membership without switching profiles and delivers an earlier real 200 after the denial.
- **Fix SHA:** 86acbca
- **Found by:** review-agent

## I-0111 · issue · 2026-11-30 05:02

- **Stage:** 4
- **Title:** Correct fix SHA in X-0067
- **Body:** X-0067 contains an incorrect short fix SHA entered while recording the Request details review finding. The actual fix is 79d3f41464ba93e3a0a85fc2d18573eae61a7dfc; the next ai-correction entry supersedes that pointer. Preserve the append-only journal history.
- **Ticket:** #37

## X-0068 · ai-correction · 2026-11-30 05:02

- **Stage:** 4
- **Ticket:** #37
- **Produced:** A denied list refresh left protected saved JSON in Request details, and a late successful read could refill it.
- **Fault:** Access invalidation omitted raw response details and recorded successes before checking access generation. Clear details on list denial and discard invalidated successful reads before recording. This entry corrects the fix pointer in X-0067.
- **Fix SHA:** 79d3f41464ba93e3a0a85fc2d18573eae61a7dfc
- **Found by:** review-agent

## X-0069 · ai-correction · 2026-11-30 05:03

- **Stage:** 4
- **Ticket:** #37
- **Produced:** A 503 or network failure on the author filter masked a 401/404 on the awaiting filter, leaving protected views visible.
- **Fault:** refreshLists selected the first generic failure instead of checking every result for access loss. Prioritize a denial from either filter and cover a controlled author-filter 503 paired with a real awaiting-filter 404 in Chromium.
- **Fix SHA:** b0a3eb1d01b9a7d690aac404d4f4597697da7234
- **Found by:** review-agent

## I-0112 · issue · 2026-11-30 05:05

- **Stage:** 4
- **Title:** Reviewer GitHub verification unavailable
- **Body:** The final Standards reviewer could not perform its GitHub comment cross-check because network access failed in that review process. The primary process verified issue #37 and this run’s five-line Class alignment comment through gh issue view; no additional issue mutation was made.
- **Ticket:** #37

## X-0070 · ai-correction · 2026-11-30 05:09

- **Stage:** 4
- **Ticket:** #37
- **Produced:** Invalid proposal filters returned 400 to authenticated outsiders before checking group visibility.
- **Fault:** The collection route validated query syntax before calling the service. Add the same service authorization preflight used by other protected operations, keep the list service recheck, and test invalid filters for outsiders and cross-group members.
- **Fix SHA:** 2e71fddd6638f76fed874f5ddfc841a86f5b6f7c
- **Found by:** review-agent

## X-0071 · ai-correction · 2026-11-30 05:10

- **Stage:** 4
- **Ticket:** #37
- **Produced:** A known list access denial waited indefinitely while the sibling filter request remained pending.
- **Fault:** Promise.all delayed processing of the already received denial. Process each filter response immediately, clear protected state and invalidate outstanding reads before waiting for the sibling; Chromium now holds the author filter while the real awaiting filter returns 404.
- **Fix SHA:** 60da38266165bd2773b9ef1a3af1a044d14560ef
- **Found by:** review-agent

## X-0072 · ai-correction · 2026-11-30 05:11

- **Stage:** 4
- **Ticket:** #37
- **Produced:** A draft POST refused after membership or authentication loss left protected proposal lists visible.
- **Fault:** Draft error rendering did not invoke the shared access-invalidation path. Clear protected lists, proposal, analyses and portfolio for draft 401/404 responses while retaining only refusal details; Chromium removes membership after loading the list, then submits the real draft POST.
- **Fix SHA:** a68fc2cc8652638745c02c3703b761b175879807
- **Found by:** review-agent

## D-0161 · decision · 2026-11-30 05:14

- **Stage:** 4
- **Title:** Class alignment #37
- **Decision:** The implementation matches the Class alignment comment: one wrapped group proposal collection with caller predicates (CR-76), and proposal visibility, independent approver permission and latest-verdict rules in the service (CR-26). Reviews use the shared keyed-command transaction and a proposal-only lock; the workspace renders service responses and opens older READY analyses while retaining the latest failure. Final Spec and Standards reviews against 2ecc55807a87965c687aa867eefbce3ccc4e3c31 report no actionable findings after six corrections.
- **Reason:** ADR-0007 and ADR-0010 deliberately extend the service ownership principle with term-bound independent reviews and member-bound replay; scenario-bound approvals were considered and rejected so analysis refreshes preserve verdicts. CR-76 supplies the wrapped filtered-collection shape, not the review workflow; reference provenance remains unverified. No new course claim or evidence row is needed. Class comment verification succeeded in the primary process despite the isolated reviewer GitHub failure.

## I-0113 · issue · 2026-11-30 09:22

- **Stage:** 4
- **Title:** Resume validation sandbox blocked Chromium
- **Body:** The resumed full python3 -m pytest reached real PostgreSQL but Chromium browser setup failed because macOS bootstrap_check_in for its MachPortRendezvousServer was denied (1100) inside the workspace sandbox. A focused tests/test_browser_reviews.py -x run confirmed the launch failure before browser interaction. Re-run the unchanged full suite with host access required by Chromium and the Docker demo rehearsal; no tests are skipped.
- **Ticket:** #37

## I-0114 · issue · 2026-11-30 09:24

- **Stage:** 4
- **Title:** Resume validation sandbox blocked Docker build metadata
- **Body:** The sandboxed full suite completed with 863 passed, 47 Chromium setup errors and one demo rehearsal failure, zero skips. The demo launcher could not update Docker buildx activity metadata under the host Docker configuration (operation not permitted). I-0113 records the separate Chromium Mach-port denial. The unchanged full suite is being rerun with host access for Chromium and Docker; disposable test databases and demo projects remain isolated.
- **Ticket:** #37

## D-0162 · decision · 2026-11-30 09:28

- **Stage:** 4
- **Title:** Final validation #37
- **Decision:** VERIFIED: the resumed full python3 -m pytest passed all 911 tests with zero failures and zero skips in 255.80 seconds against real PostgreSQL, live HTTP, Chromium and the isolated Docker demo rehearsal. git diff --check and the complete START diff whitespace check passed. The saved final codex exec review reports cover the unchanged implementation through a68fc2cc8652638745c02c3703b761b175879807 against START 2ecc55807a87965c687aa867eefbce3ccc4e3c31: Spec zero actionable findings; Standards zero actionable findings. All six fixed findings are recorded in X-0066 and X-0068 through X-0072; I-0111 and X-0068 correct the preserved erroneous X-0067 pointer. D-0161 records Class alignment #37.
- **Reason:** Resume preserved all eight unpushed commits and the pending append-only journal. No duplicate Class alignment comment or journal entry was added. The primary process verified the existing five-line issue comment, completing the reviewer connectivity cross-check. Readability and documentation passes cover the review service boundary, exact-byte replay, filtered wrappers, older READY navigation, served contract and browser controls. I-0113 and I-0114 record the resumed sandbox restrictions; host validation resolved them without code changes. Author-only Apply and its approval gate remain a separate ticket.

## I-0115 · issue · 2026-11-30 09:36

- **Stage:** 4
- **Title:** Sandbox prevents process and browser checks
- **Body:** Baseline ps was denied; Chromium bootstrap_check_in failed with Permission denied (1100), causing browser fixture errors before ticket changes. Required checks are rerun with sandbox escalation; no browser coverage is skipped.
- **Ticket:** #38

## I-0116 · issue · 2026-11-30 09:48

- **Stage:** 4
- **Title:** Review CLI model unavailable
- **Body:** Both read-only codex exec review axes failed before review because the configured gpt-6.2-sol model is not supported for this ChatGPT account (model_not_in_accessible_catalog). Retrying the authorized review with an accessible model, without changing user configuration or credentials.
- **Ticket:** #38

## X-0073 · ai-correction · 2026-11-30 09:49

- **Stage:** 4
- **Ticket:** #38
- **Produced:** Submitted HTTP-contract notes and control-inventory actor descriptions still described approver Apply or contained inaccurate replacement prose.
- **Fault:** The ownership change was documented in the served contract and UI but not reconciled across all submitted workflow evidence during the first pass.
- **Fix SHA:** 91d0c43
- **Found by:** review-agent

## X-0074 · ai-correction · 2026-11-30 09:49

- **Stage:** 4
- **Ticket:** #38
- **Produced:** The offline launcher rehearsal still expected a member-author 403 and allowed unapproved approver commits.
- **Fault:** Only the shared browser helpers and lightweight launcher trade setup had been adapted; the separate prepared-image rehearsal kept the milestone actor sequence.
- **Fix SHA:** 91d0c43
- **Found by:** review-agent

## X-0075 · ai-correction · 2026-11-30 09:49

- **Stage:** 4
- **Ticket:** #38
- **Produced:** Hostile Apply payload regressions sent commands as a non-author and therefore exercised 403 instead of input validation.
- **Fault:** Authorization now intentionally precedes payload parsing, so the old approver identity no longer reached the validation seam.
- **Fix SHA:** 91d0c43
- **Found by:** review-agent

## X-0076 · ai-correction · 2026-11-30 09:49

- **Stage:** 4
- **Ticket:** #38
- **Produced:** The delayed review replay state comparison omitted proposal_reviews from its independent SQL readback.
- **Fault:** The inherited atomic-commit snapshot helper predated the review table, so unchanged ledger and key rows alone did not explicitly verify review preservation.
- **Fix SHA:** 91d0c43
- **Found by:** review-agent

## I-0117 · issue · 2026-11-30 09:50

- **Stage:** 4
- **Title:** Review subprocess cannot reach GitHub
- **Body:** The Standards review completed with no actionable findings but its sandboxed gh request could not reach GitHub. Supply the already fetched issue body from a temporary file to the Spec review so both axes use the exact acceptance criteria without relying on subprocess network access.
- **Ticket:** #38

## D-0163 · decision · 2026-11-30 09:52

- **Stage:** 4
- **Title:** Class alignment #38
- **Decision:** TAUGHT CR-17: Apply protects shared cash with the portfolio lock, then locks the proposal; INTERP CR-26: current membership and author ownership are checked in the service before parsing or replay; INTERP CR-19: real HTTP barrier races reconcile balances and holdings to the opening state plus the ledger. Both read-only Standards and Spec reviews against 07d94e5528635022a9b8ee6dbde55790a5c32342 found no actionable remaining issues. Full python3 -m pytest: 921 passed, 0 skipped; standalone races: three protected cases and the isolated unsafe control passed.
- **Reason:** EXT per ADR-0007 and ADR-0009: reviews lock only the proposal and capture intent uses FOR SHARE; four deterministic PostgreSQL wait-edge proofs establish both winning orders. ADR-0003, ADR-0005 and ADR-0010 preserve version checks, atomic key outcomes and exact authorized replay. Approval intentionally survives fresh analysis. Course originals named in the Class alignment comment were opened; reference-code provenance remains unverified. Self-review corrections are X-0073 through X-0076; environment workarounds are I-0115 through I-0117.

## I-0118 · issue · 2026-11-30 09:59

- **Stage:** 4
- **Title:** Ticket #39 test environment
- **Body:** The baseline pytest run cannot launch Chromium inside the filesystem sandbox (MachPortRendezvousServer bootstrap_check_in: Permission denied). The process inventory also required unsandboxed read access; it showed only the owner wrapper launching this ticket run, no competing ticket driver. Rerun the suite with sandbox escalation so browser checks execute with no skips.
- **Ticket:** #39

## I-0119 · issue · 2026-11-30 10:01

- **Stage:** 4
- **Title:** Ticket #39 Compose build sandbox
- **Body:** The isolated live Compose harness failed at up --build inside the sandbox; Docker build cache access is outside the writable roots. The baseline suite completed with 872 passed, 48 Chromium launch errors and one Docker build failure, zero skips. Retrying the live harness and full suite outside the sandbox; no acceptance checks are disabled.
- **Ticket:** #39

## D-0164 · decision · 2026-11-30 10:03

- **Stage:** 4
- **Title:** Ticket #39 service health
- **Decision:** CP-13/14/15/17/30: Compose and the demo stack expose API database readiness, internal provider health and a loop heartbeat plus database worker probe; worker startup waits for healthy database/provider, runtime health excludes the provider. Heartbeat is container-local and stale at 15 seconds.
- **Reason:** CR-64/CR-66 configuration and core-dependency readiness; heartbeat is ENG (CR-74 gap), no worker HTTP server. Targeted health/configuration/recovery checks: 35 passed, zero skipped. Isolated clean Compose proved all four healthy, internal provider, SIGSTOP heartbeat staleness, live API during database loss, failing readiness/worker health and recovery. Sandbox restrictions were worked around with unsandboxed execution.

## D-0165 · decision · 2026-11-30 10:10

- **Stage:** 4
- **Title:** Ticket #39 correlated service logs
- **Decision:** CP-16/31: restore the admission request ID from saved scenario inputs on every claim, isolate it with ContextVar, send X-Request-ID on provider calls, and emit allowlisted JSON claim/call/ready/failed/dead-letter events. API/provider request logs share the safe ID parser and route templates; unexpected errors omit exception details.
- **Reason:** EXT of CR-60/61 across the PostgreSQL and HTTP boundaries rather than the reference same-process demonstration. Targeted correlation, health, configuration and layering checks: 69 passed, zero skipped; correlation/compensation/API/provider/recovery checks: 58 passed. Live isolated Compose proved 30 correlated events, both terminal outcomes, dead-letter after 3+3 outage attempts, independent health and sensitive-value absence. The unsafe-control test now asserts a controlled 500 and a request event rather than requiring exception text in logs. Trace: _internal/final/ticket-39-live.json; rerun: python3 _internal/final/check_ticket39.py.

## D-0166 · decision · 2026-11-30 10:11

- **Stage:** 4
- **Title:** Ticket #39 safe rollback evidence
- **Decision:** Keep rollback evidence independent of exception logging: the injected commit trigger advances a nontransactional sequence only after checking READ COMMITTED and the ledger write, then raises. The test checks the sequence, controlled 500, unchanged stored state and absence of exception detail.
- **Reason:** CP-31 forbids leaking sensitive exception values. The existing log-message assertion conflicted with the safe logging behavior. A database checkpoint preserves the original fault-location proof while HTTP logs retain only operational fields.

## I-0120 · issue · 2026-11-30 10:12

- **Stage:** 4
- **Title:** Ticket #39 review launcher configuration
- **Body:** Both read-only codex exec review runs were interrupted before reviewing: the configured review model gpt-6.2-sol is unavailable to this ChatGPT account. Optional local MCP transport startup also reported errors. Retry with invocation-only review_model/model overrides to gpt-6.1-sol (the model selected by the owner for this ticket); do not change account settings or credentials.
- **Ticket:** #39

## D-0167 · decision · 2026-11-30 10:14

- **Stage:** 4
- **Title:** Class alignment #39
- **Decision:** The completed diff matches the pre-code Class alignment comment: TAUGHT CR-64/66 environment settings and process-versus-database readiness; INTERP CR-60/61 correlation, extended across saved inputs, worker attempts and provider HTTP. ENG heartbeat health excludes provider availability. Two independent read-only codex exec review axes against START 0eb6edda75bba423210c09ffa307f6785d28123d and implementation 1d81c1e reported zero actionable Spec findings and zero Standards findings. The implementer full-diff/readability/documentation pass also found no remaining actionable findings.
- **Reason:** Original Chapter 11 pages 2-5 and 10 and Chapter 10 observability.py lines 14-77 were opened before coding; the reference provenance and same-process limit were acknowledged. Worker heartbeat is the CR-74 engineering gap, following ADR-0009 and D-0127/128/131/132. No new course evidence or stronger claim is introduced. Correlation and service-health live checks passed; the full suite remains the closing gate. No review findings required fixes or rejection.

## D-0168 · decision · 2026-11-30 10:16

- **Stage:** 4
- **Title:** Ticket #39 final verification
- **Decision:** Full python3 -m pytest passed: 929 passed, zero skipped, real PostgreSQL plus Chromium and Docker. Live standalone acceptance passed all seven groups with a 30-event correlated trace. Both independent read-only review axes against START 0eb6edda75bba423210c09ffa307f6785d28123d passed with zero findings; readability/documentation and boundary checks passed.
- **Reason:** Finalize the two planned commits by amending only the unpushed HEAD to include the post-review journal, validation record and final Closes #39 line. Runtime code and tests are unchanged from reviewed candidate 1d81c1e. Validation and full changed-path list: _internal/final/ticket-39-validation.md. Provider holds remain in memory; durable state is authoritative if a crash loses a post-commit log line.

## I-0121 · issue · 2026-11-30 10:23

- **Stage:** 4
- **Title:** Process inventory unavailable in sandbox
- **Body:** The activation process inventory command ps -axo pid,command was denied by the sandbox. Continued the single-agent owner-authorized run on clean main; no other agent process was started.
- **Ticket:** #40

## I-0122 · issue · 2026-11-30 10:24

- **Stage:** 4
- **Title:** Sandbox blocks browser and Docker verification
- **Body:** Initial baseline pytest hit Chromium bootstrap_check_in permission denied and Docker access failures under the restricted sandbox. Interrupted that run and rerun the unmodified full suite outside the sandbox; no tests will be skipped.
- **Ticket:** #40

## D-0169 · decision · 2026-11-30 10:25

- **Stage:** 4
- **Title:** Provider evidence lookup #40
- **Decision:** Extend the existing inspection-only GET with captureKey, current-process chargeCount and providerInstance; read expiry without mutating holds. Missing evidence remains MISSING, including after restart.
- **Reason:** CP-04/07/08/13/18 and ADR-0008 require read-only authority isolation and usable crash evidence. Seven tests failed before implementation; provider, control and recovery checks pass (79 tests, zero skips). CR-53/56 are INTERP; the evidence shape is ENG.

## D-0170 · decision · 2026-11-30 10:32

- **Stage:** 4
- **Title:** Durable operator findings #40
- **Decision:** A separate Compose CLI reads inspection-only evidence and appends a computed finding to the existing CAPTURE_UNRESOLVED dead letter under its outbox row lock. Retain every observation and the latest finding, with request/scenario IDs, operator, database timestamp and unknown follow-up. Preserve failure, counts and worker behavior.
- **Reason:** CP-08/29/31 and ADR-0008/0009 call for human follow-up, not repair. Reuse dead-letter JSONB instead of a new table or public endpoint. Operator tests pass (27, zero skips); isolated Compose demonstrates captured, uncharged and restart-unknown findings plus database restart durability (8 groups). Readability and operator-documentation passes completed; full suite and two-axis review follow before closure.

## I-0123 · issue · 2026-11-30 10:33

- **Stage:** 4
- **Title:** Review CLI default model unavailable
- **Body:** Both read-only codex exec review processes failed before review because the configured gpt-6.2-sol model is not supported by this ChatGPT account (model_not_in_accessible_catalog). Retry the same read-only reviews with the available gpt-6.1-sol model explicitly selected; do not change user configuration or credentials.
- **Ticket:** #40

## D-0171 · decision · 2026-11-30 10:35

- **Stage:** 4
- **Title:** Class alignment #40
- **Decision:** The implementation matches the pre-code Class alignment comment: query the provider after a lost reply (CR-53 INTERP) and durably hand exhausted recovery to a human (CR-56 INTERP). Standards and Spec reviews against cff5ad291b49e59892c63b609e1ce4ad244169a5 found no actionable findings; a full-diff self-review also found none.
- **Reason:** ADR-0008/0009 deliberately extend the course with inspection-only authority, a current-process charge count, PostgreSQL observation history and explicit unknown follow-up after provider evidence loss. No lookup or finding repairs a scenario, retries a dead job or changes its original reason/counts; no stronger TAUGHT claim or new evidence row is needed.

## D-0172 · decision · 2026-11-30 10:38

- **Stage:** 4
- **Title:** Ticket #40 acceptance and review passed
- **Decision:** Accept the two planned implementation commits after a full 963-passed, zero-skipped pytest run against real PostgreSQL, browser and Compose checks; provider-focused checks pass 79 tests, operator checks 27, and the disposable Compose operator demonstration passes all 8 groups. Standards and Spec reviews against cff5ad291b49e59892c63b609e1ce4ad244169a5 have zero actionable findings.
- **Reason:** Readability, documentation and complete-diff checks meet issue #40 and AGENTS.md. Sanitized findings and before/after outbox evidence are retained under _internal/final; provider and database restarts were confined to a unique disposable project, removed afterward. Main project volumes and .env were untouched. Finalize only the unpushed HEAD with Closes #40 and publish once after a clean-tree check.

## I-0124 · issue · 2026-11-30 10:45

- **Stage:** 4
- **Title:** Sandbox blocks baseline browser checks
- **Body:** The initial python3 -m pytest run reached the real PostgreSQL database but browser setup and demo launcher checks failed under the restricted execution sandbox. Inspecting the exact failure and rerunning with the required local process permissions; no checks will be skipped.
- **Ticket:** #41

## I-0125 · issue · 2026-11-30 10:48

- **Stage:** 4
- **Title:** Sandbox blocks disposable Compose build
- **Body:** First capture proof startup failed because Docker buildx could not write its activity file under the sandbox. Its isolated project was torn down; no main-project containers changed. Rerun the same proof outside the sandbox. Baseline pytest completed with 914 passed, 1 failed and 48 browser setup errors; isolated elevated Chromium check passes (1 passed), confirming the permission workaround.
- **Ticket:** #41

## I-0126 · issue · 2026-11-30 10:49

- **Stage:** 4
- **Title:** Restart proof interrupted concurrent pytest run
- **Body:** The first elevated full-suite run overlapped scripts/run_restart.py, which restarts the main Compose PostgreSQL container. Database-dependent browser tests errored after that restart. The standalone durability proof itself passed and retained demo rows; rerun the full suite after restart proofs finish, with no concurrent main-project restart.
- **Ticket:** #41

## D-0173 · decision · 2026-11-30 10:49

- **Stage:** 4
- **Title:** Worker capture restart proof #41
- **Decision:** CP-07/CP-26/CP-30/CP-33: standalone capture proof uses an isolated cf-recovery Compose project, authenticated provider inspection before SIGKILL, exact saved-intent HTTP readback, one charge/result/completed outbox, unchanged assets and stable provider process/container identity. Capture live run passed (pre-kill 12.255s, verified recovery 14.396s including build/startup). Existing PostgreSQL durability run also passed.
- **Reason:** ENG verification of ADR-0009 recovery boundary; CR-50/CR-15 support durable intent and restart survival. Uses .env.example with ephemeral ports and external raw logs; down preserves every volume. Pytest checks rejection of misleading evidence without restarting containers.

## I-0127 · issue · 2026-11-30 14:27

- **Stage:** 4
- **Title:** Sandbox blocks process inventory
- **Body:** The resumed run could not execute ps under the restricted sandbox. Repeated the process inventory with local process permissions: only the launcher for this authorized Codex resume matched; no concurrent Claude ticket driver was active. No application or Compose state changed.
- **Ticket:** #41

## D-0174 · decision · 2026-11-30 14:34

- **Stage:** 4
- **Title:** Worker compensation restart proof #41
- **Decision:** VERIFIED CP-08/CP-26/CP-28/CP-29: the standalone compensation run commits INVALID_PROVIDER_DATA with processing count 1 and void count 1 before SIGKILL. The replacement sends only keyed void 503 then 200, ends FAILED with PRICE_DATA_INVALID and counts 1/3, preserves two unused processing attempts and changes no assets or ledger. Provider charge count stays zero. Capture and compensation proofs both passed in separate disposable projects; measured provider uptimes rise from 10.622 to 12.617 seconds and 11.156 to 13.653 seconds respectively. PostgreSQL restart durability also passed; the full real-database pytest run passes 983 tests with zero skips.
- **Reason:** ENG verification of ADR-0009, extending the durable-intent and restart principles in CR-50/CR-15 to both recovery branches. Authenticated controls and inspection plus read-only SQL establish the crash points without a test-only worker or business-state SQL writes. Fresh projects use .env.example and ephemeral ports; external raw logs and preserved volumes keep the main project and credentials untouched.

## I-0128 · issue · 2026-11-30 14:34

- **Stage:** 4
- **Title:** Configured review model unavailable
- **Body:** The Standards and Spec codex exec review commands stopped before examining code: the configured gpt-6.2-sol review model is unavailable to this ChatGPT account (model_not_found). Local MCP transport warnings also appeared. Rerun the same read-only reviews with explicit gpt-6.1-sol model and review_model overrides, matching this authorized resume launcher, without editing account configuration or credentials. Raw failure logs remain in the external run folder.
- **Ticket:** #41

## X-0077 · ai-correction · 2026-11-30 14:36

- **Stage:** 4
- **Ticket:** #41
- **Produced:** The shared setup paragraph in the draft worker recovery guide described both commands as observing a captured hold and one charge.
- **Fault:** Self-review during the documentation pass found that capture-specific wording had become misleading when the compensation command was added. The final guide describes the shared committed checkpoint first and scopes the captured-hold requirement to capture only; compensation documents zero charges and its own committed phase. The fix is in the implementation snapshot before the journal-only HEAD amendment.
- **Fix SHA:** 49d88ef
- **Found by:** review-agent

## D-0175 · decision · 2026-11-30 14:36

- **Stage:** 4
- **Title:** Class alignment #41
- **Decision:** TAUGHT CR-50 (Chapter 9, 9.2, pp3-4) and CR-15 (Chapter 6, 6.6, pp13-14) support committed local intent and state surviving restart. Both original note passages were reopened through course_source.py in this resume. ENG the standalone Compose proofs observe PostgreSQL committed state and authenticated provider effects at two separate checkpoints, then verify completion by a replacement worker. Both Standards and Spec reviews of the complete diff against 97d260f0a4ec31870c7b6d71be2aadec322999e0 found zero actionable findings; the earlier documentation self-review correction is separately recorded.
- **Reason:** EXT ADR-0009 deliberately extends the taught pending-intent example to post-capture replay and committed compensation routing, with separate preserved processing and void budgets. Disposable Compose projects, provider identity and uptime checks, exact saved-result readback and same-key void fault controls prove the worker-only boundary without claiming provider-process durability or a bound under repeated local crashes. The existing Class alignment comment already matches this implementation, so it was not duplicated. Full real-database pytest passed 983 tests with zero skips; both live proofs and the separate PostgreSQL durability run passed.

## I-0129 · issue · 2026-11-30 14:49

- **Stage:** 4
- **Title:** Restricted local verification #42
- **Body:** The activation ps command was denied by the execution sandbox. Baseline python3 -m pytest reached real PostgreSQL but Chromium launch failed with bootstrap_check_in Permission denied and disposable Docker access failed. Rerun the full suite with approved execution access and zero skips; do not alter .env or credentials.
- **Ticket:** #42

## X-0078 · ai-correction · 2026-11-30 14:59

- **Stage:** 4
- **Ticket:** #42
- **Produced:** The first report draft said migration 001 creates a securities table.
- **Fault:** The documentation pass checked the SQL and found securities are packaged fixture data; migration 001 creates holdings and proposals with security identifiers, not a securities table. The report now lists only actual tables and states the fixture boundary. Fix SHA identifies the fixed report snapshot before the journal-only amendment.
- **Fix SHA:** f4946c7
- **Found by:** review-agent

## X-0079 · ai-correction · 2026-11-30 14:59

- **Stage:** 4
- **Ticket:** #42
- **Produced:** The first report draft attributed a trailing-newline regression test to the historical X-0002 correction and cited test_idempotency.py.
- **Fault:** The evidence pass inspected 1b7f80a and current tests: that commit documents full-string matching but adds no newline regression. The report now separates that documentation correction, current re.fullmatch implementation and the actual two-check report-time validation, without inventing historical test evidence. Fix SHA is the fixed report snapshot before the journal-only amendment.
- **Fix SHA:** f4946c7
- **Found by:** review-agent

## X-0080 · ai-correction · 2026-11-30 14:59

- **Stage:** 4
- **Ticket:** #42
- **Produced:** The first report draft described the verified non-author Apply refusal with group-1 identities.
- **Fault:** The source audit read test_apply.py and found its concrete refusal uses g2-member and g2-approver1/2, including malformed input and an existing receipt key. The report now names those actual identities and distinguishes the cross-group 404, preserving evidence rather than presenting an illustrative identity as observed. Fix SHA is the fixed report snapshot before the journal-only amendment.
- **Fix SHA:** f4946c7
- **Found by:** review-agent

## D-0176 · decision · 2026-11-30 14:59

- **Stage:** 4
- **Title:** Class alignment #42
- **Decision:** REQ CR-34-CR-42: reopened original outline section 6.2 pp4-5 through course_source.py and produced all nine parts in seven pages. Course claims reuse unchanged read rows within scope; Chapter 8 sections 8.1 and 8.5 were additionally reopened. ENG source and verification tooling stay under _internal, with the rendered PDF delivered separately in ignored dist. Both independent read-only codex exec review axes against a597eed055c0b47131e46adb43e853f6ada13b4e found zero actionable findings; the implementer evidence corrections are X-0078 through X-0080.
- **Reason:** The pre-coding comment matches the result; no accepted design or runtime behavior changes. Report-time pytest passed 983 tests with zero skips in 299.90 seconds; conformance exercised 39 with 17 named exemptions and zero untested; three protected races and the unsafe control passed. Seven rendered pages were visually read and checked for text bounds and glyphs; archive checks pass. Historical crash/operator measurements are explicitly identified. Amend only the unpushed report commit with journal and review records; owner submission remains separate.

## I-0130 · issue · 2026-11-30 15:43

- **Stage:** 4
- **Title:** Process inventory unavailable during rehearsal setup
- **Body:** Sandbox refused ps -axo pid,command with operation not permitted; process inventory could not be independently confirmed. Continue the owner-authorized single-ticket run without launching another agent process.
- **Ticket:** #43

## I-0131 · issue · 2026-11-30 15:44

- **Stage:** 4
- **Title:** Restricted browser and Docker test environment
- **Body:** Initial python3 -m pytest cannot launch Chromium: MachPortRendezvousServer bootstrap_check_in permission denied. Docker-backed demo checks also fail under restricted execution. Unchanged suite will be rerun with local execution access; no skips or credential edits.
- **Ticket:** #43

## I-0132 · issue · 2026-11-30 15:49

- **Stage:** 4
- **Title:** Local execution restored for rehearsal checks
- **Body:** Local access allowed Chromium, Docker and the filtered process inventory. The matching caffeinate process is the owner launcher for this ticket-43 Codex run, not a competing driver. Restricted full suite completed with 934 passed, 1 failed and 48 browser setup errors, no skips; local-access run supersedes it. First smoke rehearsal passed workflow, failure recovery and protected race assertions but failed recording the integral PostgreSQL sum(bigint) Decimal; converted measured cents to int before JSON recording and reran in a new disposable project.
- **Ticket:** #43

## I-0133 · issue · 2026-11-30 15:51

- **Stage:** 4
- **Title:** Existing browser history cancellation assertion during baseline
- **Body:** Local-access full suite reached 982 passed, 1 failed, 0 skipped (294.02 s). Existing test_legacy_invalid_inaccessible_and_late_reads_clear_the_plots saw an aborted groups/1/portfolio fetch where its final allowlist permits only a scenario fetch. Service/frontend code is unchanged. Restricted and local baseline runs briefly overlapped; rerun the browser file and full suite without another suite to check for timing sensitivity before any closing commit.
- **Ticket:** #43

## X-0081 · ai-correction · 2026-11-30 15:56

- **Stage:** 4
- **Ticket:** #43
- **Produced:** The initial paced-run summary reported a fixed 180-second defense reserve and checked only total duration.
- **Fault:** Self-review found that slow live work could consume the reserve while the summary still claimed all 180 seconds. Measure the gap between actual defense/end cues and fail closed below 179.9 seconds; add five timing cases.
- **Fix SHA:** b76722831af032c8ebd17c13820a04696d57453f
- **Found by:** review-agent

## X-0082 · ai-correction · 2026-11-30 16:04

- **Stage:** 4
- **Ticket:** #43
- **Produced:** The draft verification table used the final cue timestamp (600.003 s) as total rehearsal duration.
- **Fault:** Self-review against summary.json distinguished the end cue from the completed recording duration. Correct the total to the measured 600.007 s; preserve the independently measured 179.997-second defense reserve.
- **Fix SHA:** ee169b847593917779dcee7851b4a476d690d458
- **Found by:** review-agent

## D-0177 · decision · 2026-11-30 16:04

- **Stage:** 4
- **Title:** Class alignment #43
- **Decision:** REQ CR-43-CR-48: reopened original outline section 6.3 p5 via course_source.py and prepared exactly three offline slides, the real Compose workflow/failures/security/race/crash demonstrations and an individually explainable focused change. Actual paced terminal rehearsal: 600.007 seconds with a 179.997-second defense cue gap; final timing guard validates those measured cues. Final runner passed seven live groups; external defense copy showed one expected red test then 98 green tests. Live source change remains unapplied. Both independent read-only codex exec review axes against START 897c87f2ab6df8cea59ed5f65bc28033bb6f54a9 found zero actionable findings at candidate ee169b8.
- **Reason:** The pre-coding comment matches the result. ENG supporting slides/scripts stay under export-ignored _internal; recordings/logs stay in the external owner run folder. ADR-0007/0009 govern author Apply and single-charge worker recovery while provider memory survives. Full real-database/Chromium suite passed 983 tests with no skips; guard tests passed 19. Source hashes were unchanged for reused read CR rows. No new policy, service behavior or submitted material; individual speech and the instructor-directed live change remain for defense. Self-review timing corrections are X-0081 and X-0082; the latter points to the fixed candidate snapshot before this journal-only finalization amendment.

## I-0134 · issue · 2026-11-30 17:20

- **Title:** Workspace follow-up supersedes specific demo and proposal decisions
- **Body:** Owner approved credential-checked demo sign-in, a shared Write role, and revisions of trade terms on the same proposal on 2026-11-30. The current ADR-0004 prohibits login endpoints in the ordinary service, ADR-0007 and D-0107 to D-0109 use an approver role, immutable proposal terms and proposal-wide approval, and the milestone DoD 4 names role-specific denial. The follow-up spec limits sign-in to local demo mode and retains the public bearer boundary; requires independent Write-holder approval, author-only Apply and revision-aware freshness; and preserves 401, 403 and 404 evidence with self-review and non-author Apply denials. Resolve the documentation and contract changes explicitly in the owning tickets. CP-04, CP-11, CP-13, CP-20, CP-23, CP-32 and CP-33; verified CR-06, CR-24, CR-26, CR-43, CR-45 and CR-64. ADR-0007 already documents the interpretation of the proposal requirement that an approver participates in the commit. The owner confirmed independent approval and author-only Apply in the follow-up interview.

## D-0178 · decision · 2026-11-30 17:20

- **Title:** ClearFolio workspace follow-up scope
- **Decision:** Capture the owner-approved workspace workflow as a parent spec for ticket creation. The local demo has credential-checked sign-in, separate browser-profile sessions and signed-in group identity. Existing members share Write permission. The Proposals page filters My proposals and Awaiting my review and links to individual proposals. Authors revise before Apply on the same proposal; revision-specific analysis and approval gate Apply; the same reviewer clears an outstanding request; portfolio-only refresh keeps current-revision approval. Scenario charts precede Reviews, and the portfolio page shows charts based on current cash and holdings.
- **Reason:** CP-01, CP-03, CP-04, CP-09, CP-11, CP-12, CP-20, CP-23, CP-25, CP-26, CP-29, CP-32, CP-33, CP-34 and CP-35; CR-06, CR-17, CR-21, CR-24, CR-26, CR-29, CR-43 to CR-46, CR-50 and CR-76. I-0134 records the explicit scope differences. Keep ADR-0003, ADR-0009 and ADR-0010 contracts and write the superseding decision records in the owning implementation tickets.
- **ADR:** ADR-0004, ADR-0006 and ADR-0007 (superseded only as described in the follow-up spec)

## D-0179 · decision · 2026-11-30 17:28

- **Title:** Publish the ClearFolio workspace follow-up spec
- **Decision:** Published and verified open parent issue #45 at https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/45. The owner confirmed the Chromium, public HTTP and PostgreSQL concurrency seams. The issue records seven proposed tickets and stays outside the executable ticket queue.
- **Reason:** D-0178 and I-0134 capture scope and supersession. The owner split revision backend and UI work, made Portfolio depend on the shared chart controls from proposal detail, and added successor ADR and journal-pointer acceptance criteria to local demo sign-in, Write permission and the revision backend. Preserve CP-01, CP-03, CP-04, CP-09, CP-11, CP-12, CP-20, CP-23, CP-32 and CP-33; verified CR-06, CR-17, CR-21, CR-24, CR-26, CR-29, CR-43 to CR-46 and CR-76.

## D-0180 · decision · 2026-12-01 00:53

- **Stage:** 3
- **Title:** Publish the approved ClearFolio workspace tickets
- **Decision:** Published and verified issues #46–#52 as seven native sub-issues of workspace spec #45, all labeled ready-for-agent. Verified seven native blocking links: #47 by #46, #48 by #47, #49 by #48, #50 by #49, #51 by #47, and #52 by #50 and #51. The parent remains open and outside the queue. #46 is the only startable workspace ticket.
- **Reason:** The owner approved the seven-slice breakdown. D-0178, D-0179 and I-0134 govern the follow-up. Each issue has scoped CP or definition-of-done criteria and verified CR references. CR-03, CR-06, CR-17, CR-21, CR-24, CR-26, CR-29, CR-43–CR-46, CR-50 and CR-76 support the contract, authorization, concurrency, migration, outbox, rehearsal and collection decisions. No new course source was required.

## I-0135 · issue · 2026-12-01 01:19

- **Stage:** 4
- **Title:** Chromium requires sandbox exception for local validation
- **Body:** The first Chromium run failed before opening a page: macOS MachPortRendezvous bootstrap_check_in was denied by the execution sandbox. HTTP session tests passed 12 with zero skips. Run the existing Playwright setup outside the command sandbox to exercise the real browser and database; no configuration or credentials are changed.
- **Ticket:** #46

## I-0136 · issue · 2026-12-01 01:19

- **Stage:** 4
- **Title:** Expected running database is unavailable
- **Body:** The real browser run reached database setup but 127.0.0.1:5432 refused the connection; docker compose ps showed no running ordinary project containers. Start a disposable clearfolio-ticket46 Compose project with .env.example values for real-database and live validation, then tear down only that project.
- **Ticket:** #46

## D-0181 · decision · 2026-12-01 01:32

- **Stage:** 4
- **Title:** Demo-only sign-in supersedes the no-login rule
- **Decision:** ADR-0011 replaces the all-account bootstrap with configured seeded credentials, a one-account expiring HttpOnly session and an in-memory bearer bounded by the session expiry. Separate browser profiles isolate author and reviewer. Ordinary deployments expose no demo session endpoints; domain bearer verification and database authorization, including replay, are retained.
- **Reason:** Implements #46 under D-0178 and I-0134. ENG choose bounded signed local sessions rather than production account infrastructure; sign-out clears the browser cookie and page bearer, while issued credentials retain their fixed expiry. CR-24 Chapter 8 section 8.4 PDF pp5-6 and CR-64 Chapter 11 section 11.2 PDF pp2-3 were reopened through course_source.py and support verification and environment secrets, not the demo flow itself.
- **ADR:** docs/adr/0011-demo-sign-in-and-session-isolation.md

## I-0137 · issue · 2026-12-01 01:37

- **Stage:** 4
- **Title:** Configured review model unavailable
- **Body:** Both codex exec review axes stopped before review because the local default review model gpt-6.2-sol is not available to this ChatGPT account; startup also reported unavailable local MCP transports. Retry the authorized read-only reviews with user configuration disabled and the available gpt-6.1-sol model, without modifying credentials or repository settings.
- **Ticket:** #46

## I-0138 · issue · 2026-12-01 01:38

- **Stage:** 4
- **Title:** Review sandbox cannot fetch the spec
- **Body:** The Spec review inspected the diff but returned a provisional verdict because its read-only sandbox could not connect to api.github.com. The parent and child issues were already fetched successfully in the implementation environment. Supply the exact #46 body directly in the independent review prompt and rerun that axis; keep the reviewer read-only and do not touch credentials.
- **Ticket:** #46

## X-0083 · ai-correction · 2026-12-01 01:41

- **Stage:** 4
- **Ticket:** #46
- **Produced:** The initial sign-in work in progress let a late unauthorized domain response close a newer session.
- **Fault:** The shared HTTP client handled 401 before the resource-specific generation guard; it did not bind sign-out to the identity generation that sent the request.
- **Fix SHA:** dc30bb4
- **Found by:** review-agent

## X-0084 · ai-correction · 2026-12-01 01:41

- **Stage:** 4
- **Ticket:** #46
- **Produced:** The visual review of the sign-in candidate showed signed-out context controls and missing section/input styling.
- **Fault:** Author display rules overrode the hidden attribute, and the new workspace wrapper moved sections outside the old direct-child CSS selectors.
- **Fix SHA:** dc30bb4
- **Found by:** review-agent

## X-0085 · ai-correction · 2026-12-01 01:41

- **Stage:** 4
- **Ticket:** #46
- **Produced:** The first demo contract draft omitted the info endpoint Origin refusal and did not model bootstrap cookie security.
- **Fault:** The common demo guard applied 403 to info as well, while the contract listed only its success and not-found cases. Cookie authentication was only described in prose.
- **Fix SHA:** dc30bb4
- **Found by:** review-agent

## X-0086 · ai-correction · 2026-12-01 01:41

- **Stage:** 4
- **Ticket:** #46
- **Produced:** Final browser regressions retained profile-picker and single-auth-scheme assumptions.
- **Fault:** The test helper waited for the previous request group while sign-in now selects the account home group; it tried hidden group controls before login. Swagger tests selected dialog-wide credential and Close buttons even after cookie security added a second form.
- **Fix SHA:** b760f4e
- **Found by:** review-agent

## D-0182 · decision · 2026-12-01 01:43

- **Stage:** 4
- **Title:** Class alignment #46
- **Decision:** The final change matches the existing pre-coding Class alignment comment. TAUGHT CR-24 bearer verification remains on every protected operation and replay; TAUGHT CR-64 secrets come from environment configuration and are absent from response logs. ENG ADR-0011 implements a credential-checked one-account session only in explicit loopback demo mode, with independent profiles and ordinary bearer authorization retained.
- **Reason:** Both independent review axes against 01d83b0d90945ad2ade168a855e51a0c56a14c79 reported no actionable findings. The implementation reopened Chapter 8 section 8.4 PDF pp5-6 and Chapter 11 section 11.2 PDF pp2-3 through course_source.py; source checksum verification is clean. The reviewers could read CR rows and ADRs but their read-only sandbox could not reach GitHub or original PDFs; the verbatim child spec was supplied to the Spec axis. ADR-0011 and D-0181 deliberately scope the exception to ADR-0004. Self-review corrections X-0083 to X-0086 are recorded separately.

## X-0087 · ai-correction · 2026-12-01 01:48

- **Stage:** 4
- **Ticket:** #46
- **Produced:** The full-suite browser evidence check treated a sign-out-canceled proposal read as an unexpected failure, despite all domain and session behavior passing.
- **Fault:** The network-failure allowlist contained only the deliberately dropped draft POST. Credential transitions now also intentionally abort the active protected read; the separate guarded profile proves a delivered obsolete result cannot render.
- **Fix SHA:** 5464617
- **Found by:** review-agent

## D-0183 · decision · 2026-12-01 01:54

- **Stage:** 4
- **Title:** Demo sign-in verification complete
- **Decision:** Issue #46 is complete at implementation candidate 5464617. The final python3 -m pytest run passed 998 tests with zero skips in 322.23 seconds, including real PostgreSQL, Chromium profiles, session expiry, ordinary Swagger bearer flow, offline packaged demo and submission archive checks. Live conformance passed with 54 exercised pairs, 17 existing named infrastructure exemptions and zero untested pairs. Both independent review axes against START 01d83b0d90945ad2ade168a855e51a0c56a14c79 reported no actionable findings on the final candidate.
- **Reason:** ADR-0011 and D-0181 scope the local exception; D-0182 records class alignment. Self-review corrections X-0083 through X-0087 are fixed and recorded. Original course passages were reopened and source hashes verified clean. The disposable clearfolio-ticket46 project used .env.example values and was torn down including only its own volume; launcher test projects cleaned up. The ordinary .env and main project volumes were untouched. Supporting evidence is _internal/frontend/evidence/demo-sign-in-46.md; the closing commit adds only journal and evidence.

## I-0139 · issue · 2026-12-01 09:51

- **Stage:** 4
- **Title:** Process inventory sandbox denial
- **Body:** The read-only ps process inventory was denied by the command sandbox before implementation. Continue the owner-authorized single-ticket run without starting another implementation process; only the explicitly authorized codex exec review will be used for review.
- **Ticket:** #47

## I-0140 · issue · 2026-12-01 09:52

- **Stage:** 4
- **Title:** Chromium launch denied inside command sandbox
- **Body:** The test-first browser run failed at Chromium startup: MachPortRendezvous bootstrap_check_in Permission denied (1100). No page was opened. Rerun the same tests outside the command sandbox with the existing Playwright setup; do not skip browser or database checks.
- **Ticket:** #47

## X-0088 · ai-correction · 2026-12-01 10:03

- **Stage:** 4
- **Ticket:** #47
- **Produced:** The first shared-chart candidate removed readout cells on clear and joined legend labels without separating whitespace.
- **Fault:** Generalizing from paired series to dynamic series replaced persistent readout nodes; cleared-state evidence still needs blank cells, and adjacent labels need readable text separation. Retain blank cells and rebuild populated controls on render.
- **Fix SHA:** b53e693
- **Found by:** review-agent

## X-0089 · ai-correction · 2026-12-01 10:03

- **Stage:** 4
- **Ticket:** #47
- **Produced:** The first route candidate lost a remembered detail on a group round trip, and a follow-up could redirect browser Back from the list into the detail again.
- **Fault:** Page navigation and group-context restoration shared state without distinguishing explicit list navigation. Track detail browsing during group changes and reset it from the actual URL on entry or popstate.
- **Fix SHA:** b53e693
- **Found by:** review-agent

## X-0090 · ai-correction · 2026-12-01 10:03

- **Stage:** 4
- **Ticket:** #47
- **Produced:** Browser helpers sampled portfolio values before rendering and immediately navigated while initial protected reads were pending.
- **Fault:** A response event is earlier than rendered state. Wait for aria-busy false, numeric version and completed initial lists. Verify the active Portfolio view and no-holdings visibility; inactive-page comparisons assert the rendered empty-state flag. No response, ledger or authorization assertion was removed.
- **Fix SHA:** b53e693
- **Found by:** review-agent

## X-0091 · ai-correction · 2026-12-01 10:03

- **Stage:** 4
- **Ticket:** #47
- **Produced:** The narrow saved-history screenshot clipped the end of the Proposed direct label.
- **Fault:** The shared SVG retained an 84-unit right margin while narrow text uses a larger font. Increase the margin to 104 units without changing saved values, domains or inspection behavior.
- **Fix SHA:** b53e693
- **Found by:** review-agent

## X-0092 · ai-correction · 2026-12-01 10:03

- **Stage:** 4
- **Ticket:** #47
- **Produced:** The first navigation regression run retained Open buttons, simultaneous visible list filters, hidden-page refresh controls and the old review-before-analysis keyboard sequence.
- **Fault:** The test actions described the previous combined page. Follow visible navigation and linked rows, select Awaiting my review explicitly, use detail snapshot refresh, and assert keyboard traversal in the approved analysis-before-review order while retaining saved-data, denial, replay and ledger checks.
- **Fix SHA:** b53e693
- **Found by:** review-agent

## I-0141 · issue · 2026-12-01 10:03

- **Stage:** 4
- **Title:** Sandbox baseline cannot run browser and Docker checks
- **Body:** The initial full-suite command inside the sandbox ended with 946 passed, 51 Chromium setup errors and one launcher failure because Chromium MachPort and Docker access require the command sandbox exception. Focused unsandboxed Chromium regressions subsequently passed 31 with zero skips; run the complete suite with that access, preserving all checks and the main Compose project.
- **Ticket:** #47

## X-0093 · ai-correction · 2026-12-01 10:06

- **Stage:** 4
- **Ticket:** #47
- **Produced:** Spec review reproduced Refresh proposal rendering terms and Reviews at /proposals while Scenario analysis and Apply stayed hidden.
- **Fault:** The retained active ID enabled Refresh on the collection page, but refreshProposal loaded data without selecting its canonical detail route. A real Chromium regression first failed the detail URL assertion. Refresh now selects the group/proposal detail URL before reading; both navigation tests pass.
- **Fix SHA:** 2b47d17
- **Found by:** review-agent

## D-0184 · decision · 2026-12-01 10:08

- **Stage:** 4
- **Title:** Class alignment #47
- **Decision:** The implementation matches the pre-coding Class alignment comment: TAUGHT CR-76 uses the existing object-wrapped proposals collection and its service predicates; TAUGHT CR-08 preserves thin routes and inward dependencies. ENG D-0178 supplies page routes, linked rows, default filters and analysis-before-review. Saved-history charts share rendering and inspection for one or paired series; values and eligibility remain service-owned.
- **Reason:** Reopened Chapter 2 sections 2.2 and 2.7 PDF pp4 and 16, the reference listEvents example L13-39, and Chapter 5 section 5.3 PDF pp4-5 through the registered helper; source checksum verification is clean. Both independent read-only review axes against e72487d500c9fb27f8ae7acb9c16f423933e3150 through 2b47d17 report no remaining actionable findings. Initial Spec finding is fixed and journaled as X-0093. ADR-0007 permissions and immutable terms remain unchanged in this slice; successor ADR ownership stays with the sign-in, Write and revision slices in parent #45. No public API representation or operation changed.

## D-0185 · decision · 2026-12-01 10:15

- **Stage:** 4
- **Title:** Proposal workspace navigation verification complete
- **Decision:** Issue #47 implementation candidate 2b47d17 passed the final full python3 -m pytest suite: 1003 passed, zero skips in 310.87 seconds, against real PostgreSQL and Chromium. An earlier full run passed 1003 in 307.11 seconds. The focused browser suite passed 31; the review regression first failed, then both navigation tests passed after the fix. Standards and Spec independently reviewed the full START-to-candidate diff and reported no remaining actionable findings.
- **Reason:** CP-01, CP-04, CP-11, CP-20, CP-23, CP-26, CP-33, CP-34 and CP-35 are exercised through route/list/direct-link/reload, lifecycle/failure recovery, saved paired and one-series history, legacy summary, review/Apply, stale and outsider checks. Live disposable Compose with .env.example values passed provider-backed scenario, independent review, author Apply, receipt, applied-list and Back/Forward checks; HTTP conformance exercised 54 pairs with 17 existing named infrastructure exemptions and zero untested pairs. The project and only its own volume were removed. The ordinary .env and main volumes were untouched. D-0184 records class alignment; X-0088 through X-0093 record every fixed self-review or independent finding. Supporting verification is _internal/frontend/evidence/proposal-navigation-47.md.

## I-0142 · issue · 2026-12-01 11:15

- **Stage:** 4
- **Title:** Process inspection unavailable in sandbox
- **Body:** The activation check ps -axo pid,args failed with operation not permitted. The owner authorized this one-agent main-branch run; no other agent process was started. Required review will use only codex exec review.
- **Ticket:** #48

## I-0143 · issue · 2026-12-01 11:18

- **Stage:** 4
- **Title:** Chromium blocked by command sandbox
- **Body:** Focused browser validation failed before test execution: Chromium bootstrap_check_in MachPortRendezvousServer returned Permission denied (1100), followed by SIGTRAP. Rerun required real Chromium checks using the command sandbox exception; do not skip browser tests.
- **Ticket:** #48

## D-0186 · decision · 2026-12-01 11:23

- **Stage:** 4
- **Title:** Shared Write permission successor to ADR-0007
- **Decision:** ADR-0012 supersedes only the separate approver role and its former 403 witness. Migration 006 converts all existing drafting memberships to write, preserving stable subjects, membership keys, authorship, saved outcomes and ledger history. Writers independently review each other; only the author may Apply or replay Apply after approval. Unknown-author restrictions remain unchanged.
- **Reason:** Issue #48 under D-0178 and I-0134; CP-01, CP-04, CP-09, CP-12, CP-18, CP-20, CP-23, CP-33 and CP-34. Reopened CR-26 Chapter 8 section 8.5 PDF p7 and CR-29 Chapter 6 section 6.8 PDF pp14-15 support service ownership checks and ordered migrations. Shared Write is ENG; legacy database role spellings remain equivalent aliases, and older app instances must be drained.
- **ADR:** docs/adr/0012-shared-group-write-permission.md

## I-0144 · issue · 2026-12-01 11:24

- **Stage:** 4
- **Title:** Configured review model unavailable
- **Body:** The read-only Standards codex exec review exited 1 before reviewing: configured model gpt-6.2-sol is not supported by this ChatGPT account (model_not_in_accessible_catalog). It also reported unavailable optional MCP transport at loopback. Inspect the local model catalog and rerun the authorized review with a supported model; no repository or credential configuration changes.
- **Ticket:** #48

## I-0145 · issue · 2026-12-01 11:37

- **Stage:** 4
- **Title:** Review sandbox could not fetch the issue
- **Body:** The first Spec codex exec review reported GitHub unreachable and therefore reviewed only the supplied requirements. The parent process successfully fetched the exact issue #48 body with gh into a temporary file. Repeat the full Spec axis using that local source before closing.
- **Ticket:** #48

## X-0094 · ai-correction · 2026-12-01 11:44

- **Stage:** 4
- **Ticket:** #48
- **Produced:** Initial author guidance compared context().profile to the proposal author.
- **Fault:** Readability review found that context exposes subject, not profile. Use context().subject; both Chromium directions verify the author and independent reviewer messages.
- **Fix SHA:** 61b76ee
- **Found by:** review-agent

## X-0095 · ai-correction · 2026-12-01 11:44

- **Stage:** 4
- **Ticket:** #48
- **Produced:** Seed validation initially rejected legacy member/approver rows even though the migration and services retained them as Write aliases.
- **Fault:** Deployment compatibility review exposed inconsistent startup behavior. Normalize aliases only for validation, preserve stored rows, and add failing-then-passing restart cases for both spellings.
- **Fix SHA:** 61b76ee
- **Found by:** review-agent

## X-0096 · ai-correction · 2026-12-01 11:44

- **Stage:** 4
- **Ticket:** #48
- **Produced:** The existing Apply browser assertion expected the prior note without the new author-only guidance.
- **Fault:** The behavior intentionally gained an authorship explanation. Preserve its full exact-message assertion with the added guidance; the real non-author 403 and author receipt/replay checks remain.
- **Fix SHA:** 61b76ee
- **Found by:** review-agent

## X-0097 · ai-correction · 2026-12-01 11:44

- **Stage:** 4
- **Ticket:** #48
- **Produced:** The frontend role-boundary assertion still expected two role-label reads.
- **Fault:** The shared Write label needs only the outsider comparison. Require exactly that one role read and keep all permission, SQL, signing, finance and storage boundary checks.
- **Fix SHA:** 0548b31
- **Found by:** review-agent

## X-0098 · ai-correction · 2026-12-01 11:44

- **Stage:** 4
- **Ticket:** #48
- **Produced:** The startup migration assertion still expected five recorded steps.
- **Fault:** Migration 006 was added but the startup regression was omitted from the migration expectation pass. Require six recorded steps; both startup tests pass.
- **Fix SHA:** 8f3f394
- **Found by:** review-agent

## X-0099 · ai-correction · 2026-12-01 11:44

- **Stage:** 4
- **Ticket:** #48
- **Produced:** The expanded populated-upgrade snapshot used a nonexistent analysis_outbox table.
- **Fault:** Self-review expansion used an inferred table name instead of the existing outbox schema. Snapshot the actual outbox table, retaining populated READY scenarios, reviews, saved commands and ledger history in the preservation assertion.
- **Fix SHA:** c6e8a17
- **Found by:** review-agent

## I-0146 · issue · 2026-12-01 12:46

- **Stage:** 4
- **Title:** Validation interrupted by browser timing and Docker DNS failures
- **Body:** Second full run: 1004 passed, six failed, zero skipped. Existing browser history/proposal/sign-in cases timed out during table reads or sign-in; both launcher builds failed resolving auth.docker.io; the idle-timeout recovery test observed one local callback after worker.database_unavailable. Ticket-specific cases passed. Diagnose and rerun the affected checks, then require a completely green full suite before any closing commit or push. Do not change credentials, .env or main-project volumes.
- **Ticket:** #48

## D-0187 · decision · 2026-12-01 12:48

- **Stage:** 4
- **Title:** Class alignment #48
- **Decision:** Matches the pre-coding Class alignment comment: ownership, group membership, self-review and author-only Apply checks remain in ProposalService; migration 006 is ordered and recorded and preserves pre-existing membership keys, subjects, authorship, reviews, READY scenarios, outbox rows, outcomes and ledger effects. Both independent read-only review axes passed against START 02a37b8177a04077d299e2401de5a3f39be7b8e4 after test corrections.
- **Reason:** TAUGHT CR-26 Chapter 8 section 8.5 PDF p7 supports service-level item checks; TAUGHT CR-29 Chapter 6 section 6.8 PDF pp14-15 supports migration mechanics. EXT database membership replaces scopes; ENG D-0178 and ADR-0012 choose shared Write and preserve independent review followed by author-only Apply. The successor ADR and D-0186 replace the former separate approver role and use self-review/non-author Apply as the 403 witness; immutable terms, freshness and worker guarantees stay as previously accepted.

## D-0188 · decision · 2026-12-01 12:54

- **Stage:** 4
- **Title:** Shared Write verification #48
- **Decision:** Final full python3 -m pytest passed 1010 tests with zero skips in 310.39 seconds. Both independent Standards and Spec reviews passed against START 02a37b8177a04077d299e2401de5a3f39be7b8e4. The disposable Compose/Chromium flow passed both Writer directions, provider-backed READY, self-review/non-author Apply 403, author receipts, Portfolio refresh and copied-link 404. Conformance exercised 54 pairs, with 17 named infrastructure exemptions and zero untested pairs.
- **Reason:** Acceptance criteria for #48 are covered by populated migration, public HTTP and two-profile Chromium tests, the successor ADR-0012 and D-0186 pointer, updated contract/glossary/demo and D-0187 Class alignment entry. X-0094 through X-0099 record fixed findings; I-0142 through I-0146 record recovered environment failures. Final evidence is _internal/frontend/evidence/shared-write-48.md. Only disposable project resources were removed; .env, credentials and main volumes were preserved. Older app instances must be drained before enabling write memberships.

## I-0147 · issue · 2026-12-01 13:02

- **Stage:** 4
- **Title:** Ticket 49 sandbox verification limits
- **Body:** The sandbox refused the process inventory (ps: operation not permitted) and the baseline full suite reported browser/live-server setup errors. Rerun tests with host execution permissions to allow Chromium and local listener processes; no application or environment credentials are changed.
- **Ticket:** #49

## D-0189 · decision · 2026-12-01 13:13

- **Stage:** 4
- **Title:** Revision-scoped proposal validity and retained history
- **Decision:** ADR-0013 supersedes immutable proposal terms and proposal-wide approval in ADR-0007 and D-0108 through D-0109. Authors edit DRAFT terms at the same ID; immutable revision evidence and verdict history persist. Outstanding requests cross revisions until the requesting reviewer approves the current revision; Portfolio-only refresh retains that revision approval.
- **Reason:** Issue #49 under parent #45 and D-0178/I-0134. Explicit revision history preserves closed legacy responses and saved keyed outcomes; row locks and expectedRevision protect new writes. Keep ADR-0003/0005/0006/0009/0010 guarantees. CR-03/06/17/18/21/29/50 were checked through original notes; revision workflow is EXT/ENG.
- **ADR:** docs/adr/0013-proposal-revisions-and-review-history.md

## I-0148 · issue · 2026-12-01 13:16

- **Stage:** 4
- **Title:** Ticket 49 review configuration unavailable
- **Body:** The authorized codex exec review process could not start: the host configuration selects gpt-6.2-sol, which the account rejects as model_not_in_accessible_catalog, and optional MCP transports were unavailable. Retry with --ignore-user-config so the review uses the supported CLI defaults; no credential or persistent configuration changes.
- **Ticket:** #49

## X-0100 · ai-correction · 2026-12-01 13:17

- **Stage:** 4
- **Ticket:** #49
- **Produced:** The stale review/admission race simulated the winning edit with SQL instead of invoking its HTTP command.
- **Fault:** Self-review found that this did not fully exercise the public edit path across the lock wait. Both competitors now use HTTP and PostgreSQL wait edges establish their order.
- **Fix SHA:** 16c798e
- **Found by:** review-agent

## X-0101 · ai-correction · 2026-12-01 13:18

- **Stage:** 4
- **Ticket:** #49
- **Produced:** The first revision test set checked status invalidation but lacked an explicit Apply proof after fresh current-revision analysis with an old approval.
- **Fault:** Self-review found this central gate needed direct HTTP evidence. The new test proves both an old approval and its exact replay remain insufficient until current-revision approval.
- **Fix SHA:** a269258
- **Found by:** review-agent

## X-0102 · ai-correction · 2026-12-01 13:18

- **Stage:** 4
- **Ticket:** #49
- **Produced:** The new revision conformance exemptions inherited an evidence label naming only old tickets.
- **Fault:** Self-review found the label did not identify their actual 500/503 fault-injection tests. Revision exemptions now point to #49 tests/test_revisions.py while retaining the prior operation-specific exemptions.
- **Fix SHA:** 8a89a65
- **Found by:** review-agent

## X-0103 · ai-correction · 2026-12-01 13:18

- **Stage:** 4
- **Ticket:** #49
- **Produced:** The first Swagger revision test selected both the table header and rendered response status.
- **Fault:** Validation found a strict-mode locator ambiguity. The assertion now waits for the tbody status, then compares the rendered JSON; focused Chromium and disposable Compose checks pass.
- **Fix SHA:** 2138241
- **Found by:** review-agent

## X-0104 · ai-correction · 2026-12-01 13:18

- **Stage:** 4
- **Ticket:** #49
- **Produced:** The no-oversell assertion attempted to compare min(quantity) with zero when a valid full SELL left no holdings.
- **Fault:** Validation found that SQL MIN returns NULL for the empty set. The assertion now requires zero negative holdings and still verifies one ledger effect; it does not weaken the no-oversell gate.
- **Fix SHA:** 2138241
- **Found by:** review-agent

## X-0105 · ai-correction · 2026-12-01 13:20

- **Stage:** 4
- **Ticket:** #49
- **Produced:** Revision edit checked unsupported security and oversized quantity before detecting changed bytes on an already bound key.
- **Fault:** The Spec review identified that this returned INVALID_TRADE instead of the documented IDEMPOTENCY_KEY_REUSED. Reproduced with failing HTTP tests, then moved trade eligibility into the command after replay lookup; new invalid commands still roll back their key.
- **Fix SHA:** deef5cc
- **Found by:** review-agent

## D-0190 · decision · 2026-12-01 13:21

- **Stage:** 4
- **Title:** Class alignment #49
- **Decision:** The final implementation matches the pre-coding alignment: TAUGHT contract-first live conformance and old-consumer checks, row locks, same-transaction replay outcomes, ordered migrations and atomic scenario/outbox admission. EXT expectedRevision binds immutable terms and worker inputs; ENG ADR-0013 supplies revision history and review eligibility. Thin HTTP routes retain service-owned gates.
- **Reason:** Both review axes were run against START 25cb5818be87639a777c61a7111cac16be4c29e5 with #49 as spec and AGENTS.md plus course-sources.md as standards. The Spec replay-precedence finding was reproduced, fixed and re-reviewed without actionable findings; X-0100 through X-0105 record all six corrections. Original CR-03/06/17/18/21/29/50 notes were opened through course_source.py, with clean source verification. D-0189 points to successor ADR-0013 under D-0178/I-0134; worker compensation, independent approval and author Apply remain intact.

## D-0191 · decision · 2026-12-01 13:27

- **Stage:** 4
- **Title:** Ticket 49 verification complete
- **Decision:** Final python3 -m pytest passed 1046 tests with zero skips in 353.44 seconds. Focused revision/concurrency/upgrade/Chromium/conformance checks passed 37 tests. Both independent review axes against START have no actionable remaining findings; all six corrections have journal records. Readability and documentation passes are complete.
- **Reason:** The disposable clearfolio-ticket49 Compose project used .env.example values and verified real provider-backed revision scenarios, Chromium Swagger, request clearance, author Apply, exact replay and db/api/worker restart with saved history unchanged. Conformance exercised 64 operation/status pairs with 21 named infrastructure exemptions and zero untested pairs. Teardown removed only that project and its volume. Source hashes and diff checks are clean; .env, credentials and main project volumes were untouched. Full evidence: _internal/final/ticket-49-validation.md.

## I-0149 · issue · 2026-12-01 13:34

- **Stage:** 4
- **Title:** Process inventory requires sandbox exception
- **Body:** The initial ps process inventory was denied by the command sandbox. Repeated the read-only inventory outside the sandbox to check the single-implementer prerequisite; no process was started or stopped.
- **Ticket:** #50

## I-0150 · issue · 2026-12-01 13:36

- **Stage:** 4
- **Title:** Chromium startup blocked by command sandbox
- **Body:** The first new workspace revision test could not launch Chromium: MachPortRendezvous bootstrap_check_in permission denied. Re-run the existing browser setup outside the command sandbox against the real PostgreSQL database; no browser settings, credentials or environment files change.
- **Ticket:** #50

## X-0106 · ai-correction · 2026-12-01 13:48

- **Stage:** 4
- **Ticket:** #50
- **Produced:** New edit, history and confirmation controls had browser tests but no registered control-inventory rows.
- **Fault:** The workspace implementation omitted the inventory maintenance requirement in docs/control-inventory.md.
- **Fix SHA:** b296873453fab8b572f7a6601cf66d4c6c0eea9f
- **Found by:** review-agent

## X-0107 · ai-correction · 2026-12-01 13:50

- **Stage:** 4
- **Ticket:** #50
- **Produced:** Apply stayed enabled for a READY current revision even when independent approval was missing or changes were outstanding.
- **Fault:** The control checked scenario identity but only described review blockers in text instead of enforcing the displayed gate.
- **Fix SHA:** 93183d18f0dfb0f6dfa8c414809c51dfd2949055
- **Found by:** review-agent

## I-0151 · issue · 2026-12-01 16:20

- **Stage:** 4
- **Title:** Ticket 50 resumed Chromium sandbox restriction
- **Body:** The resumed focused browser run could not launch Chromium: MachPortRendezvous bootstrap_check_in returned Permission denied under the workspace sandbox (six setup errors). Rerun the same tests with host execution permission; no source, browser or credential configuration changes.
- **Ticket:** #50

## X-0108 · ai-correction · 2026-12-01 16:21

- **Stage:** 4
- **Ticket:** #50
- **Produced:** The new delayed revision-save test fetched inside the interception callback and could inspect the interception list before Playwright dispatched it.
- **Fault:** The test assumed click completion guaranteed route callback delivery; the resume keeps the real mutation and explicitly waits for the held request before fetching and delivering or dropping its response.
- **Fix SHA:** f87982c8902f7f7af53742671f67f4af4255fba0
- **Found by:** review-agent

## D-0192 · decision · 2026-12-01 16:26

- **Stage:** 4
- **Title:** Readable saved Apply receipts in the workspace
- **Decision:** ADR-0014 adds an authenticated GET proposal receipt operation so applied detail can restore the original successful keyed outcome and ledger scenario for any current group Writer. It leaves closed proposal, revision and CommitResult responses and keyed command replay unchanged; missing historical outcomes are not rebuilt from live holdings.
- **Reason:** Issue #50 and parent #45 under D-0178 require applied evidence and receipt to stay readable after reopening. Spec review exposed the tab-memory gap. CP-01, CP-04, CP-09, CP-20, CP-23, CP-26 and CP-33; ENG new read rather than adding fields to closed legacy representations or replaying an author command. The HTTP and Chromium regressions failed before implementation.
- **ADR:** docs/adr/0014-readable-saved-apply-receipts.md

## X-0109 · ai-correction · 2026-12-01 16:28

- **Stage:** 4
- **Ticket:** #50
- **Produced:** RX-05 stale review and Apply browser responses checked status and code without validating the published error schema.
- **Fault:** The registered evidence omitted the control-inventory contract-validation requirement. Both captured 409 responses now validate against their operation schemas.
- **Fix SHA:** ebf8b53e7289c3a5478f7061aa77c5889cd23bc3
- **Found by:** review-agent

## X-0110 · ai-correction · 2026-12-01 16:28

- **Stage:** 4
- **Ticket:** #50
- **Produced:** RX-03 worker-backed historical evidence lacked schema checks on captured admissions/results and SQL proof of immutable scenario association.
- **Fault:** The registered evidence covered visible states but omitted the inventory contract and persisted-effect assertions. Admissions now bind the viewed revision; results validate and old JSON, revision links and zero ledger effects are read back from PostgreSQL.
- **Fix SHA:** 5b8507abb8a0a1a11a646bdbff24c2b62b5d378a
- **Found by:** review-agent

## X-0111 · ai-correction · 2026-12-01 16:29

- **Stage:** 4
- **Ticket:** #50
- **Produced:** Existing browser flows treated the legacy proposal GET as rendered completion, used ambiguous global field labels and asserted pre-revision scenario labels/conflict handling.
- **Fault:** The workspace now completes its authoritative revision read after the legacy GET and recovers already-applied conflicts through reads. Helpers now wait for rendered proposal/scenario state, draft locators are scoped, revision labels and not-resent recovery are asserted, and profile changes settle before another deliberate read.
- **Fix SHA:** 03af5a6faff2ca7732daaa822a41dfc625f1dd48
- **Found by:** review-agent

## X-0112 · ai-correction · 2026-12-01 16:30

- **Stage:** 4
- **Ticket:** #50
- **Produced:** Applied proposal detail lost its receipt after reload or when another Writer opened the proposal.
- **Fault:** Receipt rendering depended on the tab-local Apply response or exact-replay attempt. The new contract-first authenticated receipt read returns the original keyed outcome plus ledger scenario; the workspace restores it with proposal/identity guards and explicit read-failure recovery. HTTP and Chromium tests first failed on the missing read and now cover both Writers, unchanged saved values and delayed access changes.
- **Fix SHA:** f09d54af2ef64156f4029dab40d832094961a255
- **Found by:** review-agent

## X-0113 · ai-correction · 2026-12-01 16:32

- **Stage:** 4
- **Ticket:** #50
- **Produced:** Two older Apply browser assertions expected every receipt to remain hidden after returning to an authorized applied proposal.
- **Fault:** Those assertions predated the required read-only receipt restoration. They now compare the restored receipt while preserving cross-group hiding, non-author replay 403, exact replay equality and unchanged ledger assertions; inventory CM-06 and CM-14 describe the new read separately from command authority.
- **Fix SHA:** 9c48faf856b7e8cd4e5a00729b289e90fdfa4b1f
- **Found by:** review-agent

## D-0193 · decision · 2026-12-01 16:32

- **Stage:** 4
- **Title:** Class alignment #50
- **Decision:** Matches the pre-coding Class alignment comment: the workspace consumes the published revision-aware contract, sends the explicitly viewed revision on every mutation, distinguishes saved historical evidence, and preserves independent review followed by author Apply. Both read-only Spec and Standards reviews against START 6724fc4d29104d45f82d6c2b5910d700045bc23f have no actionable remaining findings after the receipt and evidence corrections.
- **Reason:** TAUGHT CR-32 supports validating live HTTP responses against the authored contract; REQ CR-43 requires the successful foreign-integration demonstration. EXT Chromium checks consumer interpretation of revision conflicts and immutable evidence. ENG D-0178 and successor ADR-0013 govern revisions, request clearance and approval after Portfolio-only refresh; ADR-0014 and D-0192 add a separate saved-receipt read while preserving closed legacy shapes and ADR-0010 replay. The disposable Compose flow used the actual worker/provider and independent Writer profiles; source verification was clean. The existing alignment comment was retained and no second comment posted.

## D-0194 · decision · 2026-12-01 16:38

- **Stage:** 4
- **Title:** Ticket 50 verification complete
- **Decision:** Final python3 -m pytest passed 1059 tests with zero skips in 360.53 seconds against real PostgreSQL and Chromium, after all implementation and browser assertion changes. Both independent read-only Standards and Spec review axes against START 6724fc4d29104d45f82d6c2b5910d700045bc23f report no actionable remaining findings. Readability, documentation, diff and submission-boundary passes are complete.
- **Reason:** The isolated clearfolio-ticket50 Compose project used .env.example values and verified the actual provider/worker flow in independent Writer profiles: same-URL revisions, historical evidence, request clearance, Portfolio-only freshness recovery, confirmation, saved receipt reload, exact-byte replay and copied-link 404. Conformance exercised 67 operation/status pairs, with 23 named infrastructure exemptions and zero untested pairs. Teardown removed only disposable resources; .env, credentials and main volumes were untouched. X-0106 through X-0113 record every correction, D-0193 records Class alignment #50 and ADR-0014/D-0192 records durable receipt reading. Full evidence and changed paths: _internal/final/ticket-50-validation.md.

## I-0152 · issue · 2026-12-01 16:47

- **Stage:** 4
- **Title:** Process inventory sandbox restriction
- **Body:** The sandbox denied ps while checking for concurrent ticket drivers. Retried read-only host process inventory; no credentials or configuration changed.
- **Ticket:** #51

## I-0153 · issue · 2026-12-01 16:50

- **Stage:** 4
- **Title:** Chromium sandbox launch denied
- **Body:** Initial portfolio history browser regression could not launch Chromium: MachPort bootstrap_check_in permission denied. Run the unchanged installed Playwright/Chromium stack through host execution; no browser configuration or credentials changed.
- **Ticket:** #51

## D-0195 · decision · 2026-12-01 16:53

- **Stage:** 4
- **Title:** Current-allocation Portfolio history read
- **Decision:** ADR-0015 adds an authenticated read with one nested Portfolio snapshot, configured synthetic fixture provenance and one history series. Reuse the existing repeatable-read loader and pure scenario history functions; the browser renders cash, holdings, version and chart from one response.
- **Reason:** Issue #51 and parent #45 under D-0178/I-0134. ENG a dedicated local read avoids duplicate client financial rules and provider charges; legacy Portfolio schemas and saved scenario evidence remain unchanged. ADR-0011/0012/0013 already record the required sign-in, Write and revision supersessions. CR-08 and CR-63 originals were opened through course_source.py.
- **ADR:** docs/adr/0015-current-allocation-history.md

## X-0114 · ai-correction · 2026-12-01 16:58

- **Stage:** 4
- **Ticket:** #51
- **Produced:** The Portfolio browser helper waited for snapshot fields but did not prove the history view belonged to the rendered version.
- **Fault:** Self-review of the new historical surface and the owner timing note required a rendered-state assertion. shown_portfolio now waits for the matching history version label before reading rows; existing cash, holdings, visibility and ledger checks are retained.
- **Fix SHA:** a977af6
- **Found by:** review-agent

## X-0115 · ai-correction · 2026-12-01 16:59

- **Stage:** 4
- **Ticket:** #51
- **Produced:** The new history 500/503 conformance exemptions inherited a generic evidence label naming older tickets.
- **Fault:** Self-review found that the output did not identify the actual new fault-injection coverage. Name #51 tests/test_portfolio_history.py explicitly and assert that label in the executable conformance test.
- **Fix SHA:** a9c4359
- **Found by:** review-agent

## D-0196 · decision · 2026-12-01 16:59

- **Stage:** 4
- **Title:** Class alignment #51
- **Decision:** Matches the pre-coding Class alignment comment: the authenticated route delegates inward, the service reuses one authorized repeatable-read snapshot and the pure risk/history functions, and public HTTP verifies configured-fixture results including cash against independent oracle values. The one-series workspace reuses the paired chart controls and guards obsolete responses.
- **Reason:** Both independent read-only Standards and Spec reviews against START 7ec395dba847cc26749b944e9f82fb76902a6e5b found no actionable findings. TAUGHT CR-08 Chapter 5 section 5.3 PDF pp4-5 and CR-63 Chapter 10 section 10.2 PDF pp2-3 were opened through course_source.py; financial method and presentation remain ENG under D-0178 and ADR-0015/D-0195. Existing Portfolio schemas, saved scenario histories, freshness and worker guarantees stay intact. X-0114 and X-0115 record self-review corrections; no new course evidence row was needed.

## X-0116 · ai-correction · 2026-12-01 17:06

- **Stage:** 4
- **Ticket:** #51
- **Produced:** The history read returned 500 for a valid zero-cash empty Portfolio because fixed allocation weights are undefined, hiding the otherwise readable snapshot in the new UI.
- **Fault:** Spec review found an omitted boundary state. Reproduced it first through public HTTP and Chromium, then returned the snapshot and provenance with history null and ZERO_PORTFOLIO_VALUE, published the conditional schema, and added visible unavailability plus recovery without inventing returns.
- **Fix SHA:** b404335
- **Found by:** review-agent

## D-0197 · decision · 2026-12-01 17:14

- **Stage:** 4
- **Title:** Ticket 51 verification complete
- **Decision:** Final python3 -m pytest passed 1070 tests with zero skips in 383.84 seconds after all implementation, contract, browser-helper and zero-value changes. Both final independent read-only Standards and Spec reviews against START 7ec395dba847cc26749b944e9f82fb76902a6e5b report no actionable remaining findings. Readability, documentation, course-source, diff and submission-boundary checks are complete.
- **Reason:** The disposable clearfolio-ticket51 Compose project used .env.example values and verified real Chromium inspection, narrow layout, provider-backed author Apply, coherent chart refresh, retained paired evidence and zero-value snapshot recovery. Provider inspection showed one scenario capture; conformance exercised 70 pairs with 25 named infrastructure exemptions and zero untested pairs. Teardown removed only that project and its volume. X-0114 through X-0116 record every fixed finding; D-0196 records Class alignment #51 and ADR-0015/D-0195 records the dedicated read. Final changes remain aligned with CR-08/63; undefined zero-value weights are an explicit ENG unavailability case. One development repeat read an updated PH-07 inventory after collecting the older tests; it was not release evidence. Full evidence and changed paths: _internal/final/ticket51-validation.md. Main volumes, .env and credentials were untouched.

## I-0154 · issue · 2026-12-01 17:22

- **Stage:** 4
- **Title:** Process inventory unavailable in sandbox
- **Body:** The initial ps -axo pid,command check was refused by the sandbox (operation not permitted). The owner explicitly assigned this single main-branch run; no other agent or process was started. Continue the authorized ticket without changing process state.
- **Ticket:** #52

## I-0155 · issue · 2026-12-01 17:23

- **Stage:** 4
- **Title:** Chromium launch requires host permissions
- **Body:** The initial full suite and focused rehearsal could not start Chromium inside the sandbox: MachPortRendezvous bootstrap_check_in was denied (1100). Browser checks are not skipped; rerun with host execution permissions. The archive regression separately failed as expected because the new packaged workspace demo instructions do not yet exist at HEAD.
- **Ticket:** #52

## X-0117 · ai-correction · 2026-12-01 17:27

- **Stage:** 4
- **Ticket:** #52
- **Produced:** The packaged rehearsal asserted FAILED in the READY comparison metadata field and stopped although the service correctly displayed its failure alert.
- **Fault:** Self-review of the live Chromium failure showed that non-READY analyses intentionally render in scenario-error-heading, not scenario-state. Assert the actual failure alert and explicitly request a new analysis to prove browser recovery.
- **Fix SHA:** 06d7455
- **Found by:** review-agent

## I-0156 · issue · 2026-12-01 17:28

- **Stage:** 4
- **Title:** Default review model unavailable
- **Body:** Both read-only codex exec review processes rejected the configured gpt-6.2-sol model as unavailable to the local ChatGPT account before reviewing. Retry the authorized review command with an explicit supported model and no persistent configuration change; no review pass is claimed for the interrupted runs.
- **Ticket:** #52

## I-0157 · issue · 2026-12-01 17:29

- **Stage:** 4
- **Title:** Disposable database port changed during restart proof
- **Body:** The packaged DoD gate passed checks 1-6, then restart durability restarted its disposable database configured with host port 0. Docker reassigned the published port, leaving the host test URL stale; checks 7, 8 and 10 failed with connection refused at the old port. The disposable project was torn down in finally; main Compose was not targeted. Reserve explicit free loopback ports for the rehearsal before retrying all ten checks.
- **Ticket:** #52

## X-0118 · ai-correction · 2026-12-01 17:30

- **Stage:** 4
- **Ticket:** #52
- **Produced:** The integrated runner inherited host port 0 from the worker-only proof; restarting PostgreSQL invalidated the test database URL.
- **Fault:** The standalone worker proof never restarts PostgreSQL, but the integrated DoD gate does. Self-review of the connection-refused output identified Docker port reassignment. Reuse the launcher free_port helper to reserve explicit free loopback ports before startup.
- **Fix SHA:** 79399d4
- **Found by:** review-agent

## D-0198 · decision · 2026-12-01 17:56

- **Stage:** 4
- **Title:** Class alignment #52
- **Decision:** The integrated change matches the pre-coding comment: REQ CR-43 to CR-46 supplies successful integration, handled failure, authorization and contention demonstrations. INTERP CR-65 and TAUGHT CR-66 support declared Compose dependencies and distinct health boundaries. The archived service retains the accepted two-Writer revision and author-only Apply behavior under ADR-0011, ADR-0012 and ADR-0013.
- **Reason:** Both independent read-only codex exec review axes against START 0c9e5fd42ba53fd1548f2db74dd0618132a87b14 found zero actionable findings through 79399d4. Original outline section 6.3 p5 and Chapter 11 sections 11.3-11.4 pp3-5,15-17 were reopened through course_source.py, and source verification was clean. ENG the supporting runner scopes all nested DoD/restart commands to the extracted disposable project; EXT add API, database, worker and separate provider to the course deployment shape. Successor pointers remain D-0181, D-0186 and D-0189. X-0117 and X-0118 record the self-review runner corrections; final release execution evidence is recorded separately.

## I-0158 · issue · 2026-12-01 17:56

- **Stage:** 4
- **Title:** Unexpected authentication refusal in disposable setup
- **Body:** The third packaged run stopped at its first authored HTTP request with 401 although all four containers reported healthy. It had not entered browser or DoD checks. The project was stopped in finally. Local example-config token mint/verify and current host/container UTC checks succeeded; no credential or service policy was changed. Retain this failed run and repeat from a clean disposable project rather than count it as evidence.
- **Ticket:** #52

## D-0199 · decision · 2026-12-01 21:32

- **Stage:** 4
- **Title:** Ticket 52 verification complete
- **Decision:** The resumed full python3 -m pytest passed 1071 tests with zero skips in 363.40 seconds against real PostgreSQL and host Chromium. Both independent read-only Spec and Standards reviews against START 0c9e5fd42ba53fd1548f2db74dd0618132a87b14, including working-tree records and successful packaged evidence, returned zero actionable findings. Readability, documentation, source checksum and diff passes are complete.
- **Reason:** The successful packaged run at 79399d4 exercised two isolated Writer profiles, same-URL revision 2, saved history and receipt, author Apply, refreshed Portfolio, provider failures and recovery, 401/403/404, real contention, redacted correlation and all ten clean four-service DoD checks. DoD marker runs passed 430 executions with zero skips; live conformance exercised 70 pairs with 25 named infrastructure exemptions and zero untested pairs. Old-reader/metric checks passed 17 tests with zero skips; capture and compensation crash proofs passed and all disposable projects stopped without deleting main volumes. ADR-0011/0012/0013 and successor pointers D-0181/D-0186/D-0189 are verified in the archive. D-0198 records Class alignment #52; X-0117/X-0118 record both fixed findings. Full evidence is _internal/final/ticket52-validation.md and /tmp/clearfolio-52-fourth. Offline evidence uses prepared images and Chromium external-DNS blocking, not physical network disconnection. No defense edit, submission, credential change or second alignment comment was made.

## D-0200 · decision · 2026-12-02 12:43

- **Stage:** 6
- **Title:** Refresh the learning walkthrough for the final two-Writer workflow
- **Decision:** Pin the updated walkthrough to c4d4574 and follow one proposal through queued admission, provider analysis, revision 2, independent review, author Apply and the saved receipt. Preserve the c4f333e milestone formats with pinned historical references under _internal/learning/archive/c4f333e. Keep Markdown as source and publish matching offline HTML and Word editions in the learning index.
- **Reason:** The verified package at 79399d4 exports the same files as c4d4574. Source snapshots, frontend symbols, literal commands and Word links were checked against the pinned revision. The Word walkthrough renders to eight reviewed pages. The liveness drill went red as expected and passed 98 non-network checks in a disposable copy. The authorization drill changed 202 to 403 at a Flask HTTP seam with a substitute repository and preserved author replay, outsider 404 and legacy 409.

## D-0201 · decision · 2026-12-02 12:43

- **Stage:** 7
- **Title:** Rehearse the packaged final demo from a dedicated cue sheet
- **Decision:** Use the learning final-demo editions and updated three slides for presentation, with docs/workspace-demo.md governing package setup. Show QUEUED while the named workspace worker is paused, then resume it. Stage one keyed snapshot 503 separately and show one protected cash race. Reserve three minutes or more for the live defense from a separate source copy.
- **Reason:** CP-23 and CP-33, REQ CR-43 to CR-48. The ticket #52 packaged rehearsal establishes the outcomes and supplies recorded fallback evidence. The cue helper control flow was checked with recorded worker logs and substitutes for Docker calls. The editable Word cue sheet renders to eight reviewed pages and all 17 action/result pairs stay on the same page. A timed presenter rehearsal remains pending.

## I-0159 · issue · 2026-12-02 12:43

- **Stage:** 7
- **Title:** Host sandbox blocked fresh learning-edition rehearsal
- **Body:** The sandbox refused the Docker socket, PostgreSQL loopback and Chromium process launch. The browser URL policy also rejected local-file navigation. Fresh packaged cue rehearsal, live offline browser behavior, the database-backed isolation drill and readiness checks remain unverified in this session. Verified static offline dependencies and embedded source links, the Word renders, 19 export tests and 206 targeted non-network project checks. Verified the same exported runtime contents against the earlier successful ticket #52 package.

## D-0202 · decision · 2026-12-02 12:51

- **Stage:** 7
- **Title:** Record the final packaged terminal rehearsal and refine the demo cues
- **Decision:** Document the worker container ID before the pause and resume completion messages. Capture the entire race log while displaying Protected case 1 and the original script exit status. Document the expectedRevision JSON field for fresh Analyze, Review and Apply requests after editing a proposal, including the HTTP 409 REVISION_REQUIRED response when the revision check sees it omitted. Rebuild the HTML and Word cue sheet.
- **Reason:** The owner reported a live terminal rehearsal of the package extracted from c4d4574, archive SHA-256 42ee9d28820f699967da9036c846a9135af9c22bb08fe2ddd90847fe3962fe6a. The package launch, worker pause and resume, snapshot 503 then 200 with READY on attempt 2 and one charge, protected races with exit 0, two signed-in Writers over HTTP, receipt reload, expected defense assertion and cleanup all matched. Protected case 1 returned one 201 and one 409 STALE_PORTFOLIO, leaving CAD20, C8, version 1 and one CAD80 ledger row. Frontend labels were checked in source. Chromium interaction, presenter timing and the isolation drill remain pending. The new race display was checked in sh and zsh with successful and failing fixtures. All 17 cue groups stay together in the rendered eight-page Word edition, and 24 targeted rehearsal and submission tests passed.

## D-0203 · decision · 2026-12-03 11:24

- **Stage:** 4
- **Title:** Align ClearFolio workspace with the approved mockups
- **Decision:** Use the shared paper-and-pine shell, a dedicated creation view, linked queues, a shared chart metric switch, and separate analysis, review and Apply sections. Keep advanced demo controls and exact replay reachable through disclosures. Preserve the server contract, authorization, and revision and portfolio checks.
- **Reason:** The owner approved the frontend alignment plan. Chromium moved the READY Reviews heading from 3365 to 1376 px on desktop and from 5099 to 1439 px on mobile. The desktop Portfolio Holdings heading moved from 1716 to 814 px. The full regression run passed 1071 tests and 29 focused checks passed after the final UI refinements. An isolated candidate archive passed all ten definition-of-done checks, the real two-Writer browser demo and both worker recovery proofs. Live conformance exercised 70 cases with 25 named exemptions and no untested cases. CP-20, CP-23 and CP-33. CR-43 through CR-46 REQ cover the demo witnesses. Screen comparison and diagnostics are retained with the original local visualization.

## D-0204 · decision · 2026-12-03 14:02

- **Title:** Local read-only payment browser
- **Decision:** Run a separate demo-only helper with a loopback host port, a recent metered scenario list, and live provider inspection on selection.
- **Reason:** Reuse PostgreSQL and the existing provider inspection adapter while keeping operator evidence outside the member API and submission archive.

## I-0160 · issue · 2026-12-03 14:02

- **Title:** Payment browser review corrections
- **Body:** Moved list response mapping into the service layer, named the provider outcome fields, and made the browser test wait for delayed evidence to be consumed before checking that the current selection still wins.

## D-0205 · decision · 2026-12-03 16:26

- **Stage:** 2
- **Title:** Keep successful health probes at DEBUG
- **Decision:** Amend D-0025. Keep the structured request event and correlation identifier. Log 2xx API liveness, API readiness and provider health probes at DEBUG. Failed probes, unmatched routes and other HTTP requests retain their INFO classification. CLEARFOLIO_LOG_LEVEL defaults to INFO in both Compose stacks.
- **Reason:** CP-15, CP-16 and CP-31 (REQ). CR-66 (TAUGHT, Chapter 11 §11.4) identifies the health signals. CR-60 (TAUGHT) and CR-61 (INTERP, Chapter 10 §10.4) support structured correlation across the worker hop. ENG: a configurable severity exception makes operational failures visible at the default level and retains successful probe details for investigation.

## D-0206 · decision · 2026-12-03 16:26

- **Stage:** 2
- **Title:** Seed the seven Group 1 demo states through the service
- **Decision:** After a fresh start of the isolated demo stack, create the unreviewed draft, revision-2 changes-requested draft, approved draft, READY analysis, FAILED analysis, committed proposal and receipt, and CAPTURE_UNRESOLVED dead letter through real API, worker and provider-control flows. Scope fault injection to the demo provider and scenario keys. Commit BUY 1 C first, leaving CAD90, A×1 and C×1 at v1. Start the live workflow with BUY 1 C, then revise to SELL 1 A. The live commit leaves CAD190 and C×1 at v2.
- **Reason:** Owner confirmed Phase A at Checkpoint 1. CP-23 and CP-33 (REQ, CR-43 and CR-44) call for workflow and failure evidence. CP-29 (REQ) keeps failed analysis visible and the ledger unchanged. CR-56 (INTERP, Chapter 9 §9.6) supports surfacing exhausted compensation. ENG: existing course examples cover failure branches, while seeding these seven states through the live service preserves the normal transaction and authorization checks and prepares evidence before the presentation.

## D-0207 · decision · 2026-12-03 16:26

- **Stage:** 2
- **Title:** Run a hybrid presenter walkthrough with keyboard controls
- **Decision:** Put the stdlib runner and presenter-only material under _internal. The welcome screen lists the links, including the workspace, API docs, operator view and passcode hint. Space advances, b goes back, r retries and q quits. Terminal steps render live evidence and its source link, while browser cues leave the draft, analysis, independent review, revision and author Apply in the two browser profiles. A failed step reports its error and offers retry or skip.
- **Reason:** CP-23 and CP-33 (REQ, CR-43 to CR-48). CR-57 (INTERP, Chapter 9 §9.6) supports showing defined failure outcomes. ENG: a keyboard-driven presenter runner keeps terminal work reproducible and leaves the two Writers visibly in control of their respective browser actions. The course failure examples provide evidence patterns for those cues.

## D-0208 · decision · 2026-12-03 16:26

- **Stage:** 2
- **Title:** Rehearse grader startup from the submission archive
- **Decision:** Use the existing README Compose startup on port 8000, add a quick-start links block, and rehearse it from an extracted submission archive through all ten definition-of-done checks. Align the shipped demo guide, presenter guide and its editions, and refresh the CP status table using named evidence. Preserve the existing four-service startup and keep the seed and runner outside the grader workflow.
- **Reason:** CP-14, CP-22i and CP-30 (REQ). CR-42 (REQ, outline §6.2) calls for run instructions. CR-65 (INTERP, Chapter 11 §11.3) supports a reproducible Compose environment. ENG: rehearsing the documented startup from the actual delivery format verifies the grader's entry point with the existing interface.

## D-0209 · decision · 2026-12-03 16:34

- **Stage:** 3
- **Title:** Publish the demo improvements spec and approved test seams
- **Decision:** Published GitHub issue #53 as the parent spec, with no queue label. The owner approved captured HTTP logs, fresh demo-stack state checks, runner catalogue and rehearsal, and clean archive startup with the ten definition-of-done checks.
- **Reason:** D-0205–D-0208 trace the decisions and CP/CR evidence. The GitHub CLI could not reach GitHub and the connected account did not have repository access, so the signed-in browser was used to create and verify the issue. The four-ticket breakdown awaits the owner checkpoint.

## D-0210 · decision · 2026-12-03 16:56

- **Stage:** 3
- **Title:** Publish four demo improvement implementation issues
- **Decision:** Owner approved the breakdown. Published #54 (logging), #55 (seed), #56 (runner, blocked by #55), and #57 (grader and docs, blocked by #54, #55 and #56), all referencing parent spec #53 in their bodies. The parent lists all four.
- **Reason:** D-0205–D-0209 provide the decision and course traceability. The GitHub connector could publish the issues after repository access was enabled. The CLI could not resolve api.github.com, and the connector exposes no write operation for native sub-issue or dependency links. The two independent tickets are ready-for-agent. The two dependent tickets remain outside the queue until their native blockers can be recorded.

## I-0161 · issue · 2026-12-03 18:36

- **Stage:** 4
- **Title:** Demo handoff preflight environment
- **Body:** The managed sandbox blocked GitHub access and local integration resources. GitHub reads and tracker setup succeeded on the host. The host pytest run then found the existing Compose PostgreSQL service stopped at 127.0.0.1:5432. Started the existing service with docker compose up -d --wait db before rerunning the suite.

## I-0162 · issue · 2026-12-03 18:48

- **Stage:** 4
- **Title:** Nested Standards review cannot reach GitHub
- **Body:** The Sol Standards review ran in the read-only CLI sandbox and could not fetch issue #54 from GitHub. The outer session had already opened the current body with gh on the host and passed its acceptance criteria to the independent Spec review. Standards reviewed the diff and local policy files. Both reviews reported zero actionable findings.
- **Ticket:** #54

## D-0211 · decision · 2026-12-03 18:48

- **Stage:** 4
- **Title:** Class alignment #54
- **Decision:** Preserve the liveness and readiness decisions from CR-66 and the structured correlation event from CR-60 and CR-61. Apply D-0205 to classify only matched successful HTTP probes at DEBUG for CP-15, CP-16 and CP-31.
- **Reason:** The severity selection keeps dependency failures visible at INFO and preserves on-demand probe detail. The request event and its header correlation are unchanged at either level.

## X-0119 · ai-correction · 2026-12-03 19:01

- **Stage:** 4
- **Ticket:** #55
- **Produced:** Freshness refusal suggested resetting the default project.
- **Fault:** A custom-project run could direct the presenter to delete the wrong demo volume.
- **Fix SHA:** 61a84d1
- **Found by:** review-agent

## X-0120 · ai-correction · 2026-12-03 19:01

- **Stage:** 4
- **Ticket:** #55
- **Produced:** Fault checks compared the ledger row count only.
- **Fault:** An altered ledger row could pass the unchanged-ledger assertion.
- **Fix SHA:** 34eb768
- **Found by:** review-agent

## D-0212 · decision · 2026-12-03 19:01

- **Stage:** 4
- **Title:** Class alignment #55
- **Decision:** CR-56 and CR-57 inform the visible worker outcomes and durable dead-letter evidence for CP-23, CP-29 and CP-33. Use the real application, worker and provider; surface the exhausted case in the operator view.
- **Reason:** D-0206 and ADR-0009 keep the provider faults keyed to the chosen scenarios on the isolated demo stack. Asset and ledger checks are read-only.

## I-0163 · issue · 2026-12-03 19:11

- **Stage:** 4
- **Title:** Restricted process preflight
- **Body:** Restricted execution of ps -axo pid,command failed: operation not permitted. Owner preflight confirmed Claude stopped and resume disabled; repeat the process check through the approved host path.
- **Ticket:** #56

## I-0164 · issue · 2026-12-03 19:17

- **Stage:** 4
- **Title:** Restricted disposable runner rehearsal
- **Body:** The restricted runner rehearsal failed during scripts/demo.py --prepare (exit 1) before creating its disposable stack. Docker host access is required; retain the local prepare log and rerun through the approved host path. No presenter project was stopped or reset.
- **Ticket:** #56

## I-0165 · issue · 2026-12-03 19:19

- **Stage:** 4
- **Title:** Host PostgreSQL preflight database name
- **Body:** The ordinary PostgreSQL listener on port 5432 was reachable, but a direct probe of clearfolio_test returned FATAL database does not exist. Use the repository dbfixtures maintenance connection, which creates generated test databases, for the full suite; do not reset the presenter database.
- **Ticket:** #56

## X-0121 · ai-correction · 2026-12-03 19:22

- **Stage:** 4
- **Ticket:** #56
- **Produced:** Presenter input switched between canonical and single-key mode for every key, so a key arriving while a command finished could wait for a newline.
- **Fault:** The unit key iterator did not exercise real terminal mode transitions; the PTY rehearsal exposed the timing window.
- **Fix SHA:** c193d0aab77bb14fa1967acc481fc57f027d4d64
- **Found by:** review-agent

## I-0166 · issue · 2026-12-03 21:18

- **Stage:** 4
- **Title:** Independent reviews interrupted by usage limit
- **Body:** Both original read-only GPT-6.1-Sol high CLI review logs ended with usage-limit errors and explicitly no completed review verdict. Owner resumed after the reset time. Rerun both independent review axes; do not treat the interrupted output as approval. The earlier full-suite process has no recoverable final result and will be rerun with a retained log.
- **Ticket:** #56

## X-0122 · ai-correction · 2026-12-03 21:24

- **Stage:** 4
- **Ticket:** #56
- **Produced:** The browser cue omitted refreshing lists in the already-open reviewer profile.
- **Fault:** Lists are service snapshots; switching to Awaiting my review alone did not fetch the newly created proposal.
- **Fix SHA:** 899384d
- **Found by:** review-agent

## X-0123 · ai-correction · 2026-12-03 21:24

- **Stage:** 4
- **Ticket:** #56
- **Produced:** A retried Pause worker left its later Resume worker cached as complete.
- **Fault:** The navigation cache did not invalidate the dependent worker state, so a replayed pause could strand later analysis in QUEUED.
- **Fix SHA:** 045da1a
- **Found by:** review-agent

## X-0124 · ai-correction · 2026-12-03 21:24

- **Stage:** 4
- **Ticket:** #56
- **Produced:** A failed fault-control installation resumed the admitted scenario before retry could install the intended fault.
- **Fault:** Cleanup ran unconditionally at the staging boundary and discarded the retryable paused state. Keep the scenario identity and staging state, retry the same installation, and restore on explicit skip or quit.
- **Fix SHA:** f6e0540
- **Found by:** review-agent

## X-0125 · ai-correction · 2026-12-03 21:25

- **Stage:** 4
- **Ticket:** #56
- **Produced:** Docker evidence subprocesses inherited the console stdin and could consume queued navigation keys.
- **Fault:** The command helper was designed for a launcher, not a press-space console. Give evidence commands and the race harness DEVNULL stdin so only the presenter loop reads keys; verify the behavior with a real PTY and restore canonical input and echo.
- **Fix SHA:** 0a8f01d1d6e228fcd7fa395df7144f8ba1186532
- **Found by:** review-agent

## I-0167 · issue · 2026-12-03 21:27

- **Stage:** 4
- **Title:** Browser-analysis cancellation during full suite
- **Body:** The first retained full suite ended with 1078 passed and one failure in test_analyze_follows_its_own_202_and_reviews_the_saved_snapshot: an aborted /revisions read remained in the browser request-failure witness. All preceding scenario/financial assertions passed. The isolated test passed unchanged in 5.54 seconds. No submitted runtime or existing test code changed for #56; rerun the full suite before closure and retain both logs.
- **Ticket:** #56

## X-0126 · ai-correction · 2026-12-03 21:30

- **Stage:** 4
- **Ticket:** #56
- **Produced:** Retrying a failed worker stop reported success without issuing stop again.
- **Fault:** The paused flag recorded cleanup responsibility before the command completed and was also used to skip later stops. Keep cleanup responsibility but repeat the idempotent stop on retry.
- **Fix SHA:** e8d4e7adb04e9c21edd5bfab60b9d778381b98df
- **Found by:** review-agent

## I-0168 · issue · 2026-12-03 21:32

- **Stage:** 4
- **Title:** Read-only review environment warnings
- **Body:** The read-only CLI reviews emitted optional MCP connection failures for the inactive loopback server on port 64462 and xcrun cache-write warnings. Repository git/file reads succeeded, both independent review axes produced explicit completed verdicts, and no tests or services ran inside the reviewers. The warnings were not treated as findings or approvals.
- **Ticket:** #56

## D-0213 · decision · 2026-12-03 21:32

- **Stage:** 4
- **Title:** Class alignment #56
- **Decision:** CR-57 supports the INTERP pattern of named success/failure branches with observed outcomes; CR-43 through CR-48 require the integration, handled failure, security refusal, protected concurrency and individual-defense handoff for CP-23 and CP-33. The catalogue executes real API/SQL/log and race evidence and leaves the two-Writer workflow visible in separate profiles.
- **Reason:** D-0206 and D-0207 approve the seeded quantities and ENG catalogue/console adaptation. Original reference lines and notes/outline pages were opened before coding. Independent Standards and Spec CLI reviews completed; every fixed finding is recorded with its fix SHA. No course claim treats the reference code as verified provenance or the cue-only defense as performed.

## X-0127 · ai-correction · 2026-12-03 21:33

- **Stage:** 4
- **Ticket:** #56
- **Produced:** Apply cues used the older Commit proposal label instead of the live Apply trade control.
- **Fault:** The cue sheet retained the older wording. The two-profile rehearsal confirmed the current button label; both author and refused non-author cues now name it, with a catalogue regression.
- **Fix SHA:** 814d00676346fafdc1b356e113dd54834933f605
- **Found by:** review-agent

## I-0169 · issue · 2026-12-03 21:46

- **Stage:** 4
- **Title:** Grader rehearsal host environment
- **Body:** The single archive rehearsal of 0bf4ae4 hit a Docker Buildx sandbox filesystem denial updating .docker/buildx/activity/.tmp-default244239781; readme-up.log retains the failure. Continued the same archive/startup through authorized host access; check_dod.py ran once and all ten checks passed. Ordinary PostgreSQL occupied default port 5432; only 92537afc2f05 was temporarily stopped and restored healthy. Presenter containers and original volumes were preserved. Evidence: /tmp/clearfolio-57-grader-r897jpcz/commands.json, results.txt, dod.log and restoration.txt. No automatic approval-review rejection occurred.
- **Ticket:** #57

## I-0170 · issue · 2026-12-03 21:46

- **Stage:** 4
- **Title:** Learning edition export environment
- **Body:** Default python3 lacked python-docx during toolkit export and keep_demo_cues. A disposable temporary virtual environment supplied python-docx 1.2.0 and export completed; all six Word pages were rendered and inspected. Toolkit build.mjs does not support --help; documented invocations succeeded. Delegated CLI also reported an unavailable local PyCharm MCP endpoint during startup/shutdown; shell work was unaffected. No repository dependency or global environment change was required.
- **Ticket:** #57

## I-0171 · issue · 2026-12-03 21:46

- **Stage:** 4
- **Title:** Git index sandbox restriction
- **Body:** Sandboxed git add could not create .git/index.lock (Operation not permitted). The following commit attempt made no commit because nothing was staged. Retrying staging and commit through the approved host path.
- **Ticket:** #57

## X-0128 · ai-correction · 2026-12-03 21:49

- **Stage:** 4
- **Ticket:** #57
- **Produced:** The CP-14 proof initially named excluded tests/test_submission_package.py visibly in submitted requirements.
- **Fault:** A supporting-tool reference crossed the submission documentation boundary; the working-tree archive-link self-check caught it before the docs commit.
- **Fix SHA:** 17a4a81
- **Found by:** review-agent

## D-0214 · decision · 2026-12-03 21:50

- **Stage:** 4
- **Title:** Class alignment #57
- **Decision:** CR-65 INTERP: the unchanged declared four-service Compose environment was reproduced from the exact 0bf4ae4 submission archive, with all ten DoD checks passing. CR-42 REQ: README and the shipped demo guide now distinguish grader startup, bearer tokens, launcher sign-in and clean/seeded baselines. Both independent read-only Sol Standards and Spec reviews found no actionable findings.
- **Reason:** D-0205–D-0208 and D-0209 authorize the ENG one-archive rehearsal and runner-catalogue documentation pass. No course runtime pattern or accepted policy changed. CP-14 and CP-30 are supported by check_dod.py; CP-22i, CP-23, CP-29 and CP-33 retain explicit evidence gaps. Presenter containers and original volumes were preserved.

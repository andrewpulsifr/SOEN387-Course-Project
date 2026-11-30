# Accepted concurrency evidence

These are the accepted race cases required by the milestone definition of done. <!-- Grill Q12; _internal/docs/stage-plan.md section 4 --> All four cases are executable with `python3 tests/run_races.py` and under pytest (`tests/test_races.py`, protected `dod1`, unsafe `dod2`). The command prints every response and final state and exits nonzero if any expectation fails. Protected cases use the production PostgreSQL adapter; only the unsafe control injects a test adapter.

## Course basis and adaptation

Chapter 7 PDF p6 teaches: "SELECT ... FOR UPDATE reads the row and locks it until the transaction ends." `<Ref>/chapter7/service.py` lines 49-64 implements the protected transaction. Pages 7-8 explain versions spanning transactions; ClearFolio uses the expected version to reject approval of an obsolete scenario in addition to serializing commits. `<Ref>` is the course's reference code base and `<A2>` is the author's Assignment 2 service. <!-- Aliases: _internal/course/course-references.md -->

The unsafe lost-update example on p4 can violate the business invariant without violating the row's nonnegative CHECK. ClearFolio therefore checks ledger reconciliation as well as the displayed balance. `<Ref>/chapter7/race.py` uses concurrent workers and delay; the accepted unsafe harness adds a deterministic post-read barrier.

## Independent initial state

The three protected cases run in the same test-only harness as the unsafe control: it starts the real HTTP service against a disposable database in the Compose PostgreSQL instance and re-creates state per case. The demo database is never touched. Each case uses fresh disposable database state with CAD100 cash, no shares and portfolio version 0. Add fictional security C with 61 aligned constant CAD10 prices beside A and B in the shared fixture. Each BUY is eight C, costing CAD80. Its linked scenario must be READY and analyzed at version 0, and commit sends `expectedVersion: 0`.

For the two-proposal case the callers are two different current authors, g2-member and g2-approver2; g2-approver1 independently approves both. Same-proposal and identical-key cases use that proposal's author for both calls. Winner identity is nondeterministic. The response multiset and final state are deterministic. Request bodies described as the same must contain exactly the same bytes, consistent with ADR-0005.

## Protected cases

| Case | Concurrent requests | Required responses | Stored key outcomes |
| --- | --- | --- | --- |
| Two proposals against limited cash | Different proposals, linked scenarios and keys | One 201; one 409 `STALE_PORTFOLIO` with `currentVersion: 1` | 2 |
| One proposal, two keys | Same proposal, scenario and raw body; different keys | One 201; one 409 `PROPOSAL_ALREADY_COMMITTED` | 2 |
| Same key replayed | Same group, proposal path, raw body and key | Two 201 responses with identical stored body and transaction ID | 1 |

Every protected case ends with CAD20 cash, eight C, portfolio version 1 and exactly one ledger transaction. In the first case only the winning proposal is COMMITTED; the other remains DRAFT. In the other cases the single proposal is COMMITTED. Balance and holdings changes must agree with the observed opening portfolio plus the new ledger row, not merely remain nonnegative. In the protected run the second author waits on the portfolio row lock, reads version 1 after the winner commits, and returns STALE_PORTFOLIO before feasibility or writes; the second CAD80 trade cannot spend the same opening cash.

Keep `UNIQUE(proposal_id)` as a database backstop for one ledger transaction per proposal during the milestone. The service must also acquire the portfolio lock and then lock the proposal FOR UPDATE and recheck proposal state and review gates before execution. A future migration will remove this uniqueness constraint when multiple transactions per proposal are supported. For same-key retries, resolve the existing outcome before mutable proposal/version checks, after current authorization.

`tests/test_commit_concurrency.py` also holds one commit at its first trade write and observes the second waiting on PostgreSQL's `FOR UPDATE`, then checks its post-lock decision. Injected SQLSTATE 40P01 aborts after all command writes prove whole-transaction retry, rollback and the three-attempt limit. Exhaustion returns 503 with the key unbound; the same key then succeeds. SQLSTATE 40001, connection errors and constraint errors are not retried. Commit transactions explicitly use READ COMMITTED (ADR-0003). <!-- D-0026, D-0030 -->

## Review and capture intent ordering

`tests/test_apply_locking.py` observes an actual `pg_blocking_pids` edge between
independent PostgreSQL connections before releasing the winning transaction.
Apply locks the portfolio, then the proposal `FOR UPDATE`; review locks only
the proposal. A change request that commits first makes Apply return
`CHANGES_REQUESTED`. Apply that commits first makes a fresh review return
`PROPOSAL_ALREADY_COMMITTED`. Neither losing operation changes the ledger or
the latest verdicts.

The same tests hold the worker's proposal `FOR SHARE` lock until capture intent
commits. If Apply owns the proposal lock first, the worker waits, rechecks the
committed proposal and writes no intent; its real provider hold is voided. If
intent owns the share lock first, Apply waits until that intent commits. Apply
can then finish using an older approved READY analysis, and the worker captures
and publishes its saved result after Apply has finished. Both orders leave
exactly one trade. This extends CR-17's pessimistic resource lock and CR-19's
concurrent harness to the capture protocol in ADR-0009; it is an engineering
extension, not a course example of review or capture intent.

## Unsafe demonstration

Repeat the two-proposal case through the real HTTP service started by a test-only harness with an unsafe persistence adapter and isolated database. Force both requests to finish their reads and checks before either performs shared writes. Use a bounded barrier wait so failure is explicit, and position it before any shared lock or identifier-counter update.

Both runs start with owned proposals, independent approval and valid author commands. The unsafe adapter performs stale absolute balance/holding writes without the protected lock/version protocol. Both CAD80 trades return 201. Two ledger transactions record CAD160 of spending while displayed cash is CAD20. The ledger-implied cash is CAD100 minus CAD160, or negative CAD60, proving the inconsistency even though the stored cash remains nonnegative. The production nonnegative constraints stay in place.

Report every response and final state. The unsafe control passes only when the intended inconsistency is reproduced; the protected cases pass only when all specified outcomes and durable assertions hold. Reset only disposable harness data between cases.

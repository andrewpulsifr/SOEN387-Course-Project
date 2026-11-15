# Refresh analysis and approval after the portfolio changes

A proposal retains its trade terms and original draft version, while new scenarios can analyze that proposal against later portfolio versions. Commit requires a linked READY scenario whose analyzed version and the request's expected version match the current portfolio. A stale approver requests a fresh scenario, reviews its results and commits with a fresh idempotency key. Existing keys continue to replay their original stored outcome. READY scenario inputs and results are preserved; any same-proposal READY scenario at the current version may qualify, rather than only the latest-created scenario.

Capture multi-query portfolio reads and scenario inputs in a read-only REPEATABLE READ transaction, following `<A2>/postgres_booking.py` lines 61-72. Calculate after releasing that snapshot; publishing a READY result does not guarantee it is still current. Commit retains the READ COMMITTED row-lock protocol in ADR-0003. Chapter 7 PDF p5 explains statement versus transaction snapshots, and pp7-8 explain versions spanning requests; `<Ref>/chapter7/storage.py` lines 97-113 demonstrate version validation. The proposal PDF p3 section 5 explicitly requires a stale approver to request a new scenario. `<Ref>` is the course's reference code base and `<A2>` is the author's Assignment 2 service. <!-- Aliases: _internal/course/course-references.md -->

## GitHub comparison

GitHub distinguishes a branch being behind from an actual merge conflict. Its protected branches can require an up-to-date base, and stale-review dismissal is configurable. Merge queues test a candidate against the latest base and earlier queued changes. These are separate freshness, integration and review policies, rather than one universal GitHub policy. Sources checked:

- [Merge conflicts](https://docs.github.com/en/pull-requests/reference/merge-conflicts)
- [Protected branches: strict/loose checks and review freshness](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
- [Merge queues](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)

For ClearFolio, even trades in different securities share cash and change portfolio weights and risk. This is the domain reason to require a fresh view, rather than treating disjoint security IDs as automatically mergeable. The analogy is a design inference, not a GitHub rule about portfolios. Refresh, reanalysis and explicit approval use the existing six operations. Automatically recomputing and committing would require a new approval policy; a queue would additionally require ordering, waiting states and failure handling. Neither is worth adding to the milestone. This completes the review caveat attached to the owner's approval of Q9.

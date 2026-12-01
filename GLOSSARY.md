# Shared Paper Portfolio

ClearFolio's workspace for a group to evaluate proposed paper trades and approve changes to a shared portfolio.

## Language

**Demo sign-in**:
Credential check for a configured seeded username, available only in the
explicitly enabled loopback demo. Ordinary clients use bearer auth.

**Demo session**:
One account's signed, expiring, HttpOnly cookie scoped to `/demo`. Separate
browser profiles have independent sessions; tabs in one profile share a
cookie jar. Bootstrap returns only that account's bearer, held in page memory.
Sign-out clears the cookie and page token; issued bearers retain their fixed
expiry. See ADR-0011.

**Group**:
A collaboration boundary whose members share a portfolio and its proposals, scenarios and ledger transactions.

**Portfolio**:
A group's cash in CAD and long-only security holdings at a particular version.

**Portfolio version**:
The version of a portfolio's cash and holdings against which a scenario and Apply are evaluated. A Portfolio-only refresh preserves approval for the same proposal revision.

**Portfolio historical analysis**:
A read-only illustration of the current cash and holdings over the configured
synthetic fixture, labelled with the snapshot version. It uses fixed
valuation-date weights including zero-return cash, hypothetical daily
rebalancing, fractional analytical positions and no costs. It is not recorded
ledger performance or saved proposal scenario evidence.

**Proposal**:
A proposed BUY or SELL specifying a security and quantity. Its trade terms and original draft portfolio version are preserved, and it reserves neither cash nor shares.
_Avoid_: Order, reservation

**Proposal revision**:
Immutable side, security and quantity under one proposal identity. A substantive
author edit while DRAFT increments the revision; original terms and evidence stay
readable. Review and Apply require analysis for the current revision. See ADR-0013.

**Scenario**:
A proposal- and revision-linked analysis of current and proposed holdings at a recorded portfolio version and valuation date; its current view describes that snapshot rather than the latest live portfolio. A READY scenario preserves its inputs and results; a proposal may have several scenarios.
_Avoid_: Forecast

**Proposal commit**:
The author's final apply of an approved proposal against a selected scenario and portfolio version, resolving the proposal and applying its paper trade.
_Avoid_: Merge

**Ledger transaction**:
A recorded execution linked to a proposal and scenario, reflecting its change to cash and holdings. The milestone permits one transaction per proposal; support for multiple transactions per proposal is planned for the future.
_Avoid_: Database transaction

**Writer / Write permission**:
A group member who may draft, request scenarios and independently review another
Writer's proposal. Every formerly drafting membership has Write permission.
Stable seeded usernames containing `member` or `approver` do not name different
permissions. See ADR-0012.

**Reviewer / Approver**:
The Writer reviewing another Writer's proposal, rather than a separate role.
Every proposal commit needs an independent approval; the author cannot self-review.

**Author**:
The member who drafted a proposal, and the only person who may commit it.

**Review**:
A Writer's verdict on another Writer's current proposal revision: an approval, or
a change request with a reason. Each reviewer's latest review counts; approval is
revision-specific, while an outstanding request blocks Apply across edits until
that reviewer approves the current revision. Earlier verdicts remain in history.
_Avoid_: Sign-off

**Outsider**:
A person without membership in the target group, regardless of membership in another group.

**Valuation date**:
The final aligned fixture date, whose synthetic prices determine portfolio value, paper-trade execution prices and the fixed weights used for scenario analysis.

**Paper trade**:
A simulated BUY or SELL of a positive whole number of shares at a synthetic CAD price, without transaction costs.

**Member**:
A person with a membership in a group. Existing drafting members share Write
permission; only the author may commit an independently approved proposal.

**Idempotency key**:
A client-chosen token, unique within a group, that identifies one state-changing request (a draft, a revision, a scenario request, a review or a commit) by method, path and exact body bytes, and is bound to the member who sent it. Replaying it returns the stored outcome; reusing it for a different request returns 409.

**Outbox**:
The table in which a scenario request records the work the worker must do, in the same database transaction that creates the scenario. The worker claims one pending entry at a time and records each attempt's outcome on it.
_Avoid_: Queue (when meaning this table)

**Dead letter**:
An outbox entry whose compensation could not be confirmed within its allowance, kept for a person to reconcile with the price provider. The scenario itself is already FAILED.

**Scenario failure**:
The consumer-facing reason a scenario is FAILED, with a recommended action for the member. It never exposes holds, plans or dead letters.

**Price provider**:
The separately run service, not owned by ClearFolio, that supplies dated end-of-day prices for fictional securities under ClearFolio's data plan.
_Avoid_: Price API, feed

**Data plan**:
ClearFolio's metered allowance with the price provider. Each price request draws on it, and an exhausted plan declines further requests.
_Avoid_: Subscription (when meaning the allowance)

**Usage hold**:
A provisional draw on the data plan, placed when the provider delivers prices. It is captured when the scenario becomes READY, voided when a later step fails, and released by the provider if never captured.
_Avoid_: Reservation, refund

**Fixture**:
A versioned JSON file of fictional securities with 61 aligned dated decimal-string CAD prices, from which scenarios and the final valuation date are derived.

**Historical allocation comparison**:
A scenario's comparison of current and proposed allocations over the same dated prices using fixed valuation-date weights. It describes hypothetical cost-free daily rebalancing with fractional analytical positions, rather than the recorded whole-share ledger or a forecast.

**Growth index**:
A scenario allocation's normalized historical value, beginning at 100 and compounding its fixed-weight daily returns; it is not a cash balance in CAD.

**Rolling daily volatility**:
The sample standard deviation of an allocation's latest 20 historical daily returns, unavailable until 20 observations exist. It differs from the scenario's full-window volatility.

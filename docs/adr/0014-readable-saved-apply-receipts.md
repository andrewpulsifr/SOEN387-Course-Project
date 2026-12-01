# Readable saved Apply receipts

## Decision

Applied proposal detail restores its receipt after reload or when another current
group Writer opens it. GET `proposals/{p}/receipt` returns the original successful
Apply outcome and the ledger's scenario identity. It checks current membership
and proposal visibility in a consistent read transaction. It neither executes nor
replays a command, and exposes no idempotency key or credentials.

The immutable keyed outcome supplies cash, holdings and resulting Portfolio
version; the ledger supplies the scenario actually used. Those figures never
come from the live Portfolio. A missing proposal, DRAFT or historical trade with
no retained outcome returns group-scoped 404. The workspace explains unavailable
receipt reads and offers an explicit refresh. Saved scenario evidence remains
readable, and delayed receipt reads cannot cross a changed proposal or identity.

This extends ADR-0013's workspace consumption of revision evidence. It preserves
ADR-0010's subject-bound exact replay and ADR-0007/0012's independent approval
followed by author Apply. Existing proposal, revision and CommitResult response
shapes do not change. No schema migration or new stored receipt is needed.

## Alternatives and basis

**ENG:** Keeping the receipt only in tab memory loses it on reload. Replaying the
Apply command requires its original author and exact request/key; it is unsuitable
for another Writer reading history. Adding receipt fields to a closed existing
representation would change that consumer's contract. A separate authenticated
read reuses the saved outcome and makes the applied scenario unambiguous.

<!-- D-0192; parent #45, ticket #50; extends ADR-0013 under D-0178/I-0134. -->

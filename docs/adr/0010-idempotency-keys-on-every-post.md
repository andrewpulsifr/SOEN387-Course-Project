# Accept idempotency keys on every state-changing POST

Drafts, scenario requests and reviews accept an optional `Idempotency-Key`, beside the key that commit already requires. One shared helper serves all four: it claims the key, compares the stored request and replays the stored outcome, in the command's transaction (ADR-0005). The stored outcome records its HTTP status, so a scenario replay returns its 202. A key is bound to the member who sent it and replays only for that member, which generalizes ADR-0007's author-only commit replay. The new headers are optional so that existing clients keep working; the workspace sends a key on every POST.

The reasons are practical as well as required. A scenario request now draws on ClearFolio's data plan (ADR-0008), so a retried request without a key would bill it twice. A duplicate draft lands in reviewers' queues. A delayed retry of an earlier approval could overturn a later change request under the latest-review rule (ADR-0007). If time runs short, an operation still without a key is reported as an implementation gap rather than a narrower design.

## Considered options

- Keys on scenario requests only, with duplicate drafts and delayed review retries accepted as limitations. Least work, but it falls short of the outline's wording.
- Keys on scenario requests and drafts. It leaves the delayed review retry open, for little saving once the shared helper exists.
- No new keys. A retried scenario request would bill the data plan twice.
- Required headers on the new operations. Stricter, but it would break the milestone clients.

## Course basis

The outline (section 2, p1) asks that "state-changing operations that a client may safely retry" take idempotency keys, without excepting operations that cost nothing. Chapter 3 (3.3, p3) teaches the stored status and body replay that ADR-0005 implemented, and `<Ref>/chapter3/listing_3_1_server.py` stores successes and failures alike. Binding the key to its member is an extension. `<Ref>` is the course's reference code base. <!-- Final grill Q12: D-0130; CR-04, CR-10. Sources: _internal/course/course-references.md -->

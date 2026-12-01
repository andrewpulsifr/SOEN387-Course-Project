# Shared group Write permission

## Decision

Replace ADR-0007's separate approver role with shared **Write** permission.
Every group member who could draft may now independently review another
Writer's proposal. A Writer can draft, request analysis and review; authorship
determines who may Apply. The author cannot review their own proposal, and
only the author may Apply after independent approval. An outstanding change
request still blocks Apply. Approval and freshness retain ADR-0007 and
ADR-0006's existing behavior; revision-scoped validity belongs to a later slice.

Ordered migration 006 changes all existing `member` and `approver` memberships
to `write`. It changes no subjects, group membership keys, proposal authors,
reviews, scenarios, saved command outcomes or ledger rows. New seed data uses
`write`; stable usernames such as `g1-member` and `g1-approver1` remain login
identities, not permission names. Legacy database spellings remain accepted
Write aliases so earlier database writers can coexist during deployment.
They cannot be used to revoke review permission; remove the membership instead.
Older application instances must be drained before enabling the new workflow:
they do not understand `write`. This is an intentional authorization change,
not a claim of transparent compatibility with the former role distinction.

The service checks current database membership, group/target visibility and
author rules on every protected command, including recorded-command replay.
A non-author Apply or self-review returns 403 before input parsing or replay;
missing/invalid authentication returns 401, and lost membership or an outsider's
copied group link returns group-scoped 404. Authorized exact retries retain
their stored outcomes without repeating effects or restoring an old verdict.
Records of unknown authorship retain ADR-0007's refusal of new analysis, review
and Apply and the generic legacy-key refusal. No author is inferred or invented.

## Alternatives and consequences

Keeping separate authoring and approver permissions prevents the two signed-in
Writers from exchanging roles. Granting everyone Apply would remove the
owner's explicit author-only rule. Shared Write with independent review keeps
that separation of people while allowing either person to start a proposal.

Response shapes and stable subjects are preserved. The permission change is
documented in both OpenAPI documents before its implementation. The demo's
403 evidence uses self-review or non-author Apply, replacing the former
member-versus-approver check. Swagger/curl and the browser still expose the
service's denials; local action guidance names the author/reviewer rule.

The proposal's approver-at-commit grading requirement retains ADR-0007's
interpretation: independent approval followed by author Apply. This decision
supersedes only the separate role and its old 403 witness, not immutable terms,
proposal-wide approval, freshness, ledger locking or worker guarantees.

## Course basis

**TAUGHT:** Chapter 8, section 8.5, PDF p7 places item ownership checks in the
service layer. Chapter 6, section 6.8, PDF pp14–15 teaches versioned, ordered,
recorded migrations and compatibility during deployment. **EXT:** use database
membership plus author/non-author checks instead of token scopes. **ENG:**
shared Write and the independent-review/author-Apply sequence are the approved
product decision; the course does not teach this review workflow.
<!-- CR-26, CR-29, CR-75; D-0178, I-0134; successor pointer in project journal. -->

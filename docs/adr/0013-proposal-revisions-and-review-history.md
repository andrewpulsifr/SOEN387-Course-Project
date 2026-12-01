# Proposal revisions and review history

## Decision

An author may revise a DRAFT proposal's side, security or quantity at the same
proposal ID and URL. Each substantive edit creates immutable revision terms.
Identical terms keep the current revision. The original draft Portfolio version
never changes. Applied proposals and unknown-author legacy proposals cannot be
edited. Independent Writer approval followed by author-only Apply remains the
grading interpretation accepted in ADR-0007 and ADR-0012.

This supersedes ADR-0007's immutable proposal terms and proposal-wide approval.
Approval counts only for the current revision. A Portfolio-only refresh leaves
that revision's approval valid, preserving ADR-0006's freshness policy. Each
reviewer's latest verdict governs; an outstanding change request crosses edits
and blocks Apply until that same reviewer approves the current revision. Review
requires any READY result for the current revision; a newer FAILED attempt does
not erase it. Awaiting my review keeps that proposal until I approve its current
revision or the author applies it.

Apply requires the author, an independent current-revision approval, no outstanding
request, and a READY scenario for that revision at the live Portfolio version.
The service rechecks these gates after locking Portfolio then proposal. Edits
and reviews lock only proposal; scenario admission locks Portfolio then proposal.
An edit winning first makes an older command stale; Apply winning first closes
edits and reviews. No provider call runs under these admission locks.

## Contract and durability

GET `proposals/{p}/revisions` explicitly exposes the current revision and each
revision's immutable terms, scenario links and recorded verdict history. Existing
detail, collection, scenario, review, admission and receipt response schemas stay
unchanged. POST on that path accepts complete terms plus `expectedRevision`.
Scenario, review and Apply bodies accept `expectedRevision`; omission is allowed
only for unedited revision 1. Edited proposals refuse revision-unaware fresh
writes with `REVISION_REQUIRED`; stale explicit writes return `STALE_REVISION`.
These documented 409 additions are separate from optional failure/metric metadata
compatibility. Saved keyed outcomes keep their original shapes and status.

Current membership, visibility and author/reviewer permission precede parsing and
replay. Existing group/subject/method/path/exact-byte key semantics apply to edits.
Authorized exact replay precedes all mutable checks, including state and revision,
and cannot restore old terms or verdicts or execute another trade. Mutations,
history and saved command outcomes commit together.

Migration 007 backfills revision 1 without changing existing IDs, original draft
versions, scenario inputs/results, latest reviews, saved outcomes or ledger rows.
Unknown authors stay unknown. An insert trigger initializes the first revision;
a review trigger appends each accepted verdict while retaining the existing
latest-review key. Earlier verdicts already overwritten before this upgrade
cannot be reconstructed; their keyed outcomes remain replayable where recorded.
The new scenario revision column associates legacy inputs without rewriting them.
New admissions store revision identity and trade terms with the immutable worker
inputs. Late older-revision results remain historical and cannot enable current
review or Apply. ADR-0009's charging, capture, retries, compensation and recovery
are unchanged.

Drain older application instances before enabling edits: they cannot enforce
revision checks. Defaulted columns permit unedited older writers during migration
preparation, but this is not a mixed-version revision workflow. Deploy schema,
then the new application and worker, then enable revision clients. Workspace,
Swagger and curl consume the revision contract. The workspace sends the explicitly
viewed revision with edits, scenario requests, reviews and Apply; stale-revision
recovery reads current state and requires another deliberate action.

## Alternatives and course basis

Creating a new proposal per edit loses the stable identity and review thread.
Mutating terms in place without retained revisions makes old evidence ambiguous.
Requiring approval after every Portfolio refresh adds a gate the owner explicitly
declined. Revision-bound evidence with retained history satisfies these choices.

**TAUGHT:** Chapter 2, section 2.8, PDF pp18–19 checks the running HTTP boundary
against an authored contract. Chapter 3, section 3.7, PDF pp7–8 warns that closed
schemas forbid even additive response fields and verifies old consumers. Chapter
7, sections 7.1.3–7.1.4, PDF pp8,11 explains version checks and row locks. Chapter
6, section 6.4, PDF p8 commits mutation and replay record together; section 6.8,
PDF pp14–15 teaches ordered migrations. Chapter 9, section 9.2, PDF pp3–4 commits
local intent and its outbox atomically. **EXT:** an expected proposal revision
extends the version-check analogy across requests. **ENG:** review history,
cross-revision requests and approval after Portfolio-only refresh implement the
owner-approved product rules; the course does not prescribe that workflow.
<!-- CR-03, CR-06, CR-17, CR-18, CR-21, CR-29, CR-50; supersedes D-0108–D-0109
     under D-0178/I-0134, parent #45 and ticket #49. Journal pointer D-0189. -->

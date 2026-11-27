# Review proposals before the author commits them

The final phase adds a review step to proposals. An approver who is not the proposal's author submits a review: an approval, or a change request with a short reason. Each approver's latest review counts. Only the author may commit, and only when at least one approval exists and no change request is outstanding. Reviewing needs at least one READY scenario on the proposal. An approval attaches to the proposal rather than to a scenario, so it keeps counting when the portfolio changes and the author requests fresh analysis. The commit still needs a READY scenario at the current portfolio version (ADR-0006). Proposal terms stay immutable, so a change request has no edit to act on: the author refreshes the analysis or drafts a new proposal. The service records each proposal's author. Replaying a commit key follows the same rule: only the author, still a member, may replay, which supersedes ADR-0005's "any current approver in the group may replay the same request". A non-author's commit or replay returns 403; a commit without an approval, or with a change request outstanding, returns 409, as does a review before any READY scenario exists.

This deliberately rereads the proposal's rule that only group approvers commit a READY scenario (proposal p3, section 7) as "every commit needs an approver's approval". The owner wanted the demo to show a realistic review from each person's side, with the author performing the final apply. The milestone fused approval and apply into the approver's commit. The proposal's demo step "commit with an approver" (p5) is met by the approval that every commit now requires.

## Considered options

- Keep the approver's combined approve-and-commit, and only present two perspectives in the interface. No backend change, but no real review.
- Record the author and forbid an approver from committing their own proposal, within the existing operations. Small, but the approver still applies the trade.
- Let the author or any approver commit once the proposal is approved. This is GitHub's default for people with write access ([repository roles](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization)), but it would not make "the author applies" a rule.
- Attach an approval to one READY scenario, so fresh analysis needs a new approval. This is GitHub's opt-in stale-approval dismissal ([about protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)). The owner kept GitHub's default instead, where approvals survive new pushes.

## Consequences

- The author may commit numbers the reviewer did not see, after the portfolio changes. This is a stated limitation.
- A proposal blocked by a change request stays a DRAFT, because there is no cancel or edit operation.
- The definition-of-done authorization check now shows a member's 403 when approving, and an approver's 403 when committing someone else's proposal. The race script adds an approval during setup, and the author sends the competing commits.
- The contract gains the review operation, the author field and the new 409 codes. All are additive.

## Course basis

The course teaches no review or approval workflow; this design goes beyond it. The closest taught idea is the item-level check in the service layer (Chapter 8, 8.5, p7), which places "is this caller the author?" and "is this caller an approver other than the author?" in the service, not in the route. GitHub pull request reviews served as a workflow reference ([pull request reviews](https://docs.github.com/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/about-pull-request-reviews); [approving with required reviews](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/approving-a-pull-request-with-required-reviews)): authors cannot approve their own pull requests, a change request blocks merging under a rule until the same reviewer approves, and approvals survive new pushes unless a setting dismisses them. <!-- Final grill R1-R4b: D-0106 to D-0110 and D-0112; gap CR-75; closest CR-26. Sources: _internal/course/course-references.md -->

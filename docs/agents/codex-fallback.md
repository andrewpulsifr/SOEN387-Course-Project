# Codex fallback runbook

Codex takes over only when the owner says "use Codex", usually after the Claude driver stops on a usage limit (exit `30`) or for a design stage. Only one agent works on `main` at a time. Codex has no `/implement` or `/code-review` and does not run the `/grill-with-docs`, `/to-spec` or `/to-tickets` skills, so this file lists the equivalent steps: section 2 for a ticket, section 5 for the design interview, the spec and the tickets. Every ticket output must pass the same checks that `scripts/run-tickets.sh` applies. Course sources follow `docs/agents/course-sources.md` in every section.

Use the checkout named by the active handoff. The default fallback clone is `~/Desktop/SOEN387_Cours_Project-codex`. Use `python3`, since `python` is not on PATH.

## 0. Launch (owner)

Use the Sol model family for every Codex launch, review and delegated run in this repository. Start the CLI on `gpt-6.1-sol` at high reasoning effort from the checkout named by the active handoff. Verify GitHub issue access and the Git remote in the execution environment before claiming a ticket.

```
cd ~/Desktop/SOEN387_Cours_Project-codex
codex -m gpt-6.1-sol -c model_reasoning_effort=high -c sandbox_workspace_write.network_access=true
```

In the Codex app, select GPT-6.2-Sol at High when available, or GPT-6.1-Sol at High. In each CLI review, explicitly set `-m gpt-6.1-sol -c 'review_model="gpt-6.1-sol"' -c model_reasoning_effort=high` so the review also uses Sol. If the selected model is unavailable, select an available Sol model or report the model-access blocker. Keep the selection on the invocation or session.

## 1. Activate

1. Confirm that Claude is stopped: `ps aux | grep -E 'run-tickets|claude -p|caffeinate' | grep -v grep` prints nothing. If anything is running, stop and tell the owner.
2. The owner must disable any pending scheduled Claude resume (Claude app, Scheduled, `clearfolio-resume-driver`) before Codex claims anything. The resume only stands down while an open issue carries `owner:codex`, which is not true between Codex tickets.
3. Start from a clean `main`: run `git status --porcelain` (empty), `git checkout main`, `git pull --ff-only`, then `python3 -m pytest` (green).
4. Fetch parked Claude attempts. The driver keeps them as local branches in the main checkout and never pushes them:
   ```
   git fetch ~/Desktop/SOEN387_Cours_Project 'refs/heads/interrupted/*:refs/heads/interrupted/*' 'refs/heads/failed/*:refs/heads/failed/*'
   git branch --list 'interrupted/*' 'failed/*'
   ```
   These hold work in progress. Never delete them.

## 2. Run one ticket

Do one ticket, then stop and report. Never retry, escalate, skip or cut a ticket on your own.

1. **Pick.** Choose the lowest-numbered open issue labelled `ready-for-agent` that has no `owner:*` label and no open blockers:
   ```
   gh issue list --state open --label ready-for-agent --limit 200 --json number,labels \
     --jq '.[] | select([.labels[].name | startswith("owner:")] | any | not) | .number' | sort -n
   gh api "repos/{owner}/{repo}/issues/<N>" --jq '.issue_dependencies_summary.blocked_by // 0'   # must print 0
   ```
   Record the starting SHA: `git rev-parse HEAD`.
2. **Claim.** Run `gh issue edit <N> --add-label owner:codex`, then `gh issue comment <N> --body "claimed by codex"`.
3. **Read.** Read the whole issue body. If `interrupted/<N>` or `failed/<N>` exists, read `git diff main...<branch>` and any failure comment on the issue, and reuse what is sound.
4. **Class alignment comment, before coding.** Follow steps 1 and 4 of `docs/agents/class-alignment.md`: start from the ticket's `CR` IDs, open code lines before pages, read PDFs only through `python3 scripts/course_source.py` (never a page-image viewer), and put a claim label on the Pattern, Application and Adaptation lines. `<A2>` lookups print numbered content at the pin, so never open the A2 working tree to cite it. Post the five-line comment that starts with `Class alignment` from standard input, so no file is left in the repo.
5. **Build test-first.** Write a failing test, then the code that passes it. Meet the issue's acceptance criteria and no more. Keep the three layers: routes (HTTP only), then services (domain rules), then the data layer (SQL). A route module never imports the data layer. Reuse existing helpers and fixtures. Do not change acceptance criteria or blocking edges.
6. **Self-review**, in place of `/code-review`. Re-read the full diff (`git diff <start-sha>`) against each acceptance criterion and against `AGENTS.md`. Look for bugs, missing tests, layering breaks and stray files. Check the course claims too: each carries a label no stronger than its `CR` row supports, new evidence has its `CR` row in the ticket's commit (step 3 of `docs/agents/class-alignment.md`), any `<A2>` citation came from the pin and not the working tree, and a conflict with an accepted ADR or decision was handled as that step says (implement the decision and log an `issue`, or fail to `ready-for-human`). Fix each finding in its own commit, then record it:
   ```
   python3 scripts/journal.py add --type ai-correction --stage 4 --ticket <N> \
     --produced "<what was wrong>" --fault "<why>" --fix-sha <fix commit> --found-by review-agent
   ```
7. **Class alignment journal entry.** Follow step 5 of `docs/agents/class-alignment.md`. Its title must be exactly `Class alignment #<N>`.
8. **Environment failures.** If Docker, the database, a port or `gh` fails, add a `journal.py add --type issue --ticket <N>` entry, then work around the failure if you can.
9. **Final checks.** `python3 -m pytest` passes the full suite, and `git diff --check` and `git status --porcelain` print nothing. The last commit message says `Closes #<N>`. No commit has `Co-Authored-By` or AI attribution. Never write the real Google Drive path; write `<Drive>`.
10. **Publish.** `git push origin main`. Confirm the issue closed with `gh issue view <N> --json state`; if it is still open, run `gh issue close <N> --comment "Closed after push of <sha>."`. Do not write `_internal/docs/driver-status.md`: in the clone it is a local, gitignored file that the Claude driver never sees. The closed issue and `git log` are the record.
11. **Fail path.** If you cannot finish with a green suite:
    - commit any work in progress and run `git branch -f failed/<N> HEAD`, then `git push origin failed/<N>`
    - `git checkout main && git reset --hard <start-sha>`, and push nothing to `main`
    - swap the labels with `gh issue edit <N> --remove-label ready-for-agent --remove-label owner:codex --add-label ready-for-human`
    - comment the failing output on the issue
12. **Report** to the owner: the ticket, pass or fail, the SHA, and anything that needs a decision. Then wait.

## 3. What the driver would check

These checks come from `scripts/run-tickets.sh` and `scripts/alignment-checks.sh`. Your ticket must pass all of them:

- at least one new commit since the starting SHA, and `python3 -m pytest` green
- the last commit message contains `Closes #<N>`
- `alignment_comment_ok`: the issue has a comment with a line that reads `Class alignment`, posted after the latest `claimed by claude` comment. Post yours after `claimed by codex`.
- `alignment_journal_ok`: this run's commits add a `Class alignment #<N>` journal entry

## 4. Return to Claude

1. Finish or park the current ticket (section 2, step 10 or 11), and push.
2. Remove `owner:codex` from any ticket left unfinished: `gh issue edit <N> --remove-label owner:codex`.
3. Tell the owner that Codex has stopped. In the main checkout the owner runs `git pull --ff-only` and restarts `scripts/run-tickets.sh --next` or the driver session.

## 5. Stage runbooks: design interview, spec, tickets

Use these only after the owner says "use Codex" for that stage. Codex loads an older, `CONTEXT.md`-based skill snapshot, so ignore its `domain-modeling` and `to-*` defaults and produce what `mattpocock-skills` 1.3.2 produces, at ClearFolio's paths: the glossary is `GLOSSARY.md`, ADRs are in `docs/adr/` (house style: copy the nearest existing ADR), the journal is `scripts/journal.py add --type decision|issue`, and the tracker is GitHub Issues through `gh` (`docs/agents/issue-tracker.md`). Start from `_internal/docs/stage-plan.md` (its final-phase section gives each stage's "Start with" line) and `docs/requirements.md` section 10. Keep the claim labels and the retrieval ladder of `docs/agents/course-sources.md` throughout.

### Design interview (in place of `/grill-with-docs`)

1. Ask one question at a time, each with your recommended answer. Settle prerequisites before dependent questions. A recommendation is not the owner's decision.
2. Get facts from the code and the retrieval ladder, never by asking the owner. Before each question, explain the concepts, alternatives and trade-offs with their labels and `CR` IDs. Reopen an original page for any course claim.
3. Each accepted decision becomes a house-style ADR in `docs/adr/` (only if hard to reverse) or a `GLOSSARY.md` entry, plus a journal `decision` entry that cites the `CP` and `CR` IDs. New evidence and gaps become `CR` rows.
4. Keep `_internal/final/final-design.md` current as you go (model: `_internal/frontend/frontend-design.md`: accepted decisions, verified facts, superseded choices, open items). A later session resumes from it, the journal, the ADRs and the `CR` rows, not from chat.
5. Evidence that conflicts with an accepted ADR or decision is raised as a question, never edited in.

### Spec (in place of `/to-spec`)

1. Synthesize; do not interview again. Explore the repo, use `GLOSSARY.md` terms and respect the ADRs.
2. Propose the test seams (highest seam, as few as possible) and have the owner confirm them.
3. Write the seven sections of the 1.3.2 template (Problem Statement, Solution, User Stories, Implementation Decisions, Testing Decisions, Out of Scope, Further Notes), no file paths or code snippets, plus a traceability table `CP -> D/ADR -> CR` with labels. List requirements, accepted decisions and proposed approaches separately, and name chapters and sections only.
4. Publish one issue with `gh`. Do not label a spec `ready-for-agent`: the spec stays outside the ticket queue. Log a journal `decision` entry.

### Tickets (in place of `/to-tickets`)

1. Break the spec into vertical slices (each demoable on its own, sized for one fresh context) and show the owner the numbered breakdown with title, blocked-by and deliverable. Iterate until the owner approves.
2. Each ticket has Parent, What to build, Acceptance criteria and Blocked by, plus `## Requirements` (`CP` IDs), `## Decisions` (journal `D` or ADR IDs) and `## Class implementation references` (`CR` ID, an inline alias locator, and labelled Pattern, Application and Adaptation lines). Every acceptance criterion names its `CP` or definition-of-done item. The body must stand alone: ticket runs do not read the stage plan.
3. Publish blockers first, one issue each, with native blocking links, and apply `ready-for-agent`. Add any new source to the register and `CR` rows, and log a journal `decision` entry.

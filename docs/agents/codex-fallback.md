# Codex fallback runbook

Codex takes over ticket work only when the owner says "use Codex", usually after the Claude driver stops on a usage limit (exit `30`). Only one agent works on `main` at a time. Codex has no `/implement` or `/code-review`, so this file lists the equivalent steps. Every output must pass the same checks that `scripts/run-tickets.sh` applies.

Work in the clone at `~/Desktop/SOEN387_Cours_Project-codex`. Use `python3`, since `python` is not on PATH.

## 0. Launch (owner)

Start Codex from the clone on the frontier model at high effort, with network access. The default sandbox has no network, so `gh` and `git push` fail.

```
cd ~/Desktop/SOEN387_Cours_Project-codex
codex -m gpt-6-astra -c model_reasoning_effort=high -c sandbox_workspace_write.network_access=true
```

In the Codex app, pick GPT-6-Astra at High and turn on network access for this project.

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
4. **Class alignment comment, before coding.** Follow steps 1 and 3 of `docs/agents/class-alignment.md`. Post the five-line comment that starts with `Class alignment` from standard input, so no file is left in the repo.
5. **Build test-first.** Write a failing test, then the code that passes it. Meet the issue's acceptance criteria and no more. Keep the three layers: routes (HTTP only), then services (domain rules), then the data layer (SQL). A route module never imports the data layer. Reuse existing helpers and fixtures. Do not change acceptance criteria or blocking edges.
6. **Self-review**, in place of `/code-review`. Re-read the full diff (`git diff <start-sha>`) against each acceptance criterion and against `AGENTS.md`. Look for bugs, missing tests, layering breaks and stray files. Fix each finding in its own commit, then record it:
   ```
   python3 scripts/journal.py add --type ai-correction --stage 4 --ticket <N> \
     --produced "<what was wrong>" --fault "<why>" --fix-sha <fix commit> --found-by review-agent
   ```
7. **Class alignment journal entry.** Follow step 4 of `docs/agents/class-alignment.md`. Its title must be exactly `Class alignment #<N>`.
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

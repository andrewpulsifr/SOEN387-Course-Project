# Class alignment for ticket runs

Every ticket run follows these four steps so the code is based on course content. They add to `/implement`; they never replace or skip any of its steps. The register is `_internal/course/course-references.md` (locators) and `docs/agents/course-sources.sha256` (aliases and checksums). Adapted from Assignment 2's class-code-patterns procedure.

## 1. Before coding: post the alignment comment

Read the ticket's **Class implementation references** section. Open only what it points to, cheapest first:

1. the reference code file and lines (`<Ref>/…`, `<A2>/…`), which are small: get the real path with `python3 scripts/course_source.py "<Ref>/chapter5/app.py"`, then open it with the Read tool
2. a notes PDF page, only when the ticket names no code example: `python3 scripts/course_source.py "<Notes>/file.pdf" 4 5` prints the text of pages 4 and 5 (1-based). Do not open PDFs with the Read tool: page rendering needs `pdftoppm`, which may be missing, and costs more tokens.

If the helper exits 1, copy its `not opened (...)` reason into the comment (step 3).

Then post one issue comment that starts with the exact line `Class alignment` and has five lines:

```
Class alignment
Opened: <alias/path:lines> yes | not opened (<reason>), one entry per cited source
Pattern: <taught pattern and the example inspected>
Application: <how this ticket applies it>
Adaptation: <what changes and why, citing the ADR or decision; or "none">
```

Post it from standard input so no file is left in the repo (a stray file makes the driver's next run refuse a dirty tree):

```
gh issue comment <N> --body-file - <<'EOF'
Class alignment
Opened: ...
EOF
```

Tickets with no code pattern (Compose, README, scripts) write `Pattern: no implementation example applies (<why>)` and open nothing.

## 2. Implement

- Search the repo for existing helpers, fixtures and tests first. Reuse them, and make the smallest extension that meets the acceptance criteria.
- Domain rules stay in domain or service code, never in route handlers.
- Do not change acceptance criteria or blocking edges.

## 3. Missing sources never block

If a cited source cannot be opened (no file, no read permission, checksum warning), write `not opened (<reason>)` in the comment. Work from the pattern description in `_internal/course/course-references.md` and the ticket, and continue. Never claim to have inspected a file you could not open. Accepted decisions live in the ADRs, so a missing source never changes one. Do not pause or ask.

## 4. After `/code-review`: one journal entry

Compare the change with the comment's Pattern and Application lines, then record one entry:

```
python3 scripts/journal.py add --type decision --stage 4 --title "Class alignment #<N>" \
  --decision "<matches the pattern, or the departures and where they are>" \
  --reason "<why each departure is deliberate: ADR, decision or gap>"
```

Commit it with the ticket's work. Fixed review findings still get their own `ai-correction` entries.

## Environment failures

If the database, Docker, a port or `gh` fails, record a journal `issue` entry with `--ticket <N>` that names the failure, then work around it if you can. Do not hide it.

## What the driver checks

`scripts/run-tickets.sh` fails a ticket (it moves to `ready-for-human`) if the issue has no `Class alignment` comment from this run, or if the run's commits add no `Class alignment #<N>` journal entry. The heading may sit on any line of the comment and may carry Markdown (`##`, `**`, a code fence). "Not opened" lines are accepted. If GitHub cannot be reached for this check, the driver treats it as a tool error: it keeps the work on `interrupted/<N>`, frees the ticket and stops the queue (exit 30). Before claiming a ticket, the driver checks the register's checksums in the shell (no agent tokens, under a few seconds) and logs any missing or changed file as a warning in `_internal/docs/driver-status.md`. It never stops for that.

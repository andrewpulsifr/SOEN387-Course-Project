# Shared Paper Portfolio (ClearFolio)

SOEN 387 course project, final phase: the Phase 2 milestone service (demoed Mon Nov 16) extended with an async worker, an outbox and a separately deployed mock price provider. Demo and oral defense fall Dec 1-3; the 5-7 page report is due Thu Dec 3, 11:55 PM. Requirements are the `CP` rows in `docs/requirements.md` section 10. `_internal/docs/stage-plan.md` holds locked decisions, definition of done, the driver protocol and the final-phase "Start with" lines. In a ticket run the ticket body is self-contained: do not read the stage plan, except section 4 if a criterion needs it.

## Stack and layout

- Flask, PostgreSQL, Docker Compose. Contract-first: the OpenAPI file is the source of truth for the six operations and the error model.
- Three layers: routes (HTTP only) -> services (domain logic) -> data layer (SQL). A route module never imports the database layer.
- `scripts/` helper scripts, `tests/` pytest suite, `docs/` specs, ADRs and agent docs, `_internal/` working notes (journal, driver status and logs).
- Learning editions of the code walkthrough and demo guide (Markdown, offline HTML, Word) are in `_internal/learning/`; start at its `README.md`.

## Submission boundary

`scripts/package_submission.sh` writes `dist/clearfolio-submission.zip` from HEAD with `git archive`. The service and its submitted docs (README, GLOSSARY, contract, `docs/adr/`, the other `docs/*.md`) go in. Supporting material stays out: `_internal/`, agent files and the tooling listed in `.gitattributes`. Put new supporting material under `_internal/` or add an `export-ignore` line. Submitted docs must not link to excluded files: put journal ids and internal paths in an HTML comment (`<!-- D-nnnn -->`).

## Test command

`python3 -m pytest` from the repo root (`python` is not on PATH). The full suite must be green before any commit that closes a ticket. The restart-durability run is a standalone script, not a pytest test, because it restarts the containers.

Headless runs (`claude -p`) cannot prefix a command with `VAR=value` or use `export`: set environment in `conftest.py` or inside the script. Plain `rm`, `mv` and `touch` are refused: use `git rm`, `git mv`, `git clean -f <path>` for an untracked file, and the Write tool to create files.

Headless Bash also refuses `for` loops and `$(...)` inside quotes, a pipe into `grep` or `head`, and `cd <dir> && <git or pip command>`. A `python3 - <<'EOF'` heredoc that contains braces next to quotes is refused too: change files with the Edit and Write tools. Run one simple command per call, from the repo root. Read files with the Read tool and search them with `git grep` (headless runs have no Grep tool).

In a ticket run, `/code-review` is not done when the skill loads: run it as `mattpocock-skills:code-review`, passing the ticket `#N` as the spec and `AGENTS.md` and `docs/agents/course-sources.md` as the standards files. Run both review axes it describes, read their findings, and fix or reject each one before the commit that says `Closes #NN`.

## Commit rules

- Small commits, per ticket. The last commit of a ticket says `Closes #NN`.
- No `Co-Authored-By` and no AI attribution of any kind in commits, PR text or issue text.
- In driver runs (`claude -p "/implement #N"`) commit but never push; `scripts/run-tickets.sh` pushes after its checks.
- Never write the real Google Drive path in a committed file. Write `<Drive>` (see stage plan section 2). Drive sources are referenced by path, never copied into the repo.

## Journal

`_internal/docs/project-journal.md` is written only through `scripts/journal.py add --type {decision|ai-correction|issue}`; never edit it by hand and keep no state files. Every stage logs to it. An `ai-correction` entry needs `--ticket`, `--produced`, `--fault`, `--fix-sha` and `--found-by {review-agent|human}`; every fixed code-review finding (including the agent's own) gets one. Hard-to-reverse choices get an ADR in `docs/adr/` plus a one-line pointer in the journal.

ADRs are submitted, so a course reference in an ADR names the chapter, section and PDF page (Chapter 9, 9.2, p3) and, for code, an alias such as `<Ref>/chapter9/worker.py`. Journal ids and internal paths go in an HTML comment.

## Ticket claiming

Tickets are GitHub Issues. Take the lowest-numbered open issue labelled `ready-for-agent` with no `owner:*` label and no open blockers. Claude claims by adding `owner:claude` and commenting "claimed by claude"; Codex adds `owner:codex` and comments "claimed by codex". Add `model:sonnet` to a ticket only with a one-line reason in its body; otherwise tickets run on Opus.

## Codex fallback

Codex works only after the owner says "use Codex", one agent at a time on `main`, at any stage, from the runbook. Follow `docs/agents/codex-fallback.md`: Codex has no `/implement` or `/code-review`, so the runbook lists the equivalent steps, including the class-alignment ones, and has runbooks for the design interview, the spec and the tickets. In a Codex run, Codex pushes to `main` itself after the full suite passes.

## Course sources

Read `docs/agents/course-sources.md` before citing the course. The spec and every ticket cite the `CR` evidence rows (`_internal/course/course-references.md`) for the chapter or concept they apply, and say how it is extended or changed. Cite only `CR` rows verified against an original page or code line, with a claim label (`REQ`, `TAUGHT`, `INTERP`, `EXT`, `ENG`, `VERIFIED`, `GAP`) no stronger than the row supports.

Never cite a slide, a search hit, a catalog row or extracted text. Read PDFs and `<A2>` files only through `scripts/course_source.py`. Take requirements from `docs/requirements.md` section 10 (`CP` rows) and acceptance criteria from stage plan section 4.

Every ticket run follows `docs/agents/class-alignment.md`: post a `Class alignment` comment before coding, record a `Class alignment #N` journal entry after `/code-review`, and log environment failures as journal `issue` entries. A source that cannot be opened is noted and never blocks the run. These steps add to `/implement` and never skip any of its steps.

## Definition of done

A ticket is done when its acceptance criteria pass, `python3 -m pytest` is green, the last commit says `Closes #NN`, and decisions or corrections are in the journal. The service as a whole is done when the ten checks in stage plan section 4 pass from a clean `docker compose up`.

## Agent skills

### Issue tracker

Issues and specs live in GitHub Issues on `andrewpulsifr/SOEN387-Course-Project` (via the `gh` CLI). See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

Any re-run of `/setup-matt-pocock-skills` must target `AGENTS.md` (not `CLAUDE.md`).

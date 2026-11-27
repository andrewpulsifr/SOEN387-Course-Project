# Course sources: find, open, cite

How an agent finds a course passage, opens the original, says what it supports and cites it with an honest label. It applies to every stage (grill, spec, tickets, ticket runs, review, report) and to Claude and Codex alike. `docs/agents/class-alignment.md` is the per-ticket procedure; this file is the shared rulebook behind it. Adapted from the course's own rule that an AI suggestion is a hypothesis to verify against course material (outline section 8, `CP-24`).

## Where things live

- Requirements: `docs/requirements.md` section 10 (`CP-nn` rows, from outline 4721261 and the proposal). Never renumbered.
- Evidence: `CR` rows in `_internal/course/course-references.md` (and `course-references-final.md` if it exists), with a coverage index from `CP` to `CR`.
- Sources and aliases: `_internal/course/sources.md` (what each file is), `docs/agents/course-sources.sha256` (aliases and checksums). Write aliases (`<Notes>`, `<Ref>`, `<KB>`, `<A2>`, `<Drive>`), never a real path. Sources are referenced, never copied into the repo.
- Decisions: journal entries (`D-nnnn`), ADRs in `docs/adr/`, `GLOSSARY.md`, `docs/accepted-design.md`.

## Authority order

When sources differ, the higher rank wins:

1. Requirement documents: outline 4721261 and the proposal (pp2-5).
2. Chapter notes.
3. The book draft: primary for Chapter 12 (pp139-147), supplementary for Chapters 9-11 (the notes win on any difference). Every citation carries the caveat "removed from Moodle, last seen 2026-11-17".
4. Reference code (`<Ref>`): provenance unverified, so cite it with a critical note, and state its limits (for example, `chapter9/worker.py` never executes a refund).
5. Tutorials.
6. Slides: summaries. Open the original before citing; never cite a slide.
7. Finding aids: catalog rows, `derived/text/`, search hits, Assignment 3 records. Never cited.

Assignment 2 (`<A2>`) is the owner's prior work: a pattern source, never course authority.

## Retrieval ladder

Go down one rung at a time and stop when the question is answered from an original.

1. **Requirement.** `git grep -n "CP-25" -- docs/requirements.md _internal/course` shows the `CP` row and every `CR` row that cites it.
2. **Existing `CR` rows.** Reuse a row under the rules below instead of searching again.
3. **Locate.** `python3 scripts/course_source.py find "outbox"` searches the registered sources (case-insensitive, 40 hits at most, with a total). Narrow with `--src "<Notes>"` (a folder, file or name prefix); widen with `--all` (notes, book, slide PDFs, tutorials, code). A hit tagged `[aid]` is a slide: go to the notes. `python3 scripts/course_source.py toc "<Notes>/notes_ch9_en.pdf"` lists a PDF's sections with pages.
4. **Original.** `python3 scripts/course_source.py "<Notes>/notes_ch9_en.pdf" 7 8` prints pages 7 and 8 (1-based PDF pages; the book's printed contents page is 3 lower). For code, `python3 scripts/course_source.py "<Ref>/chapter9/worker.py"` prints the real path; open it with the Read tool and read the lines.
5. **No original found.** Follow the gap protocol.

A search hit or an extracted snippet only tells you where to look. `python3 scripts/course_source.py verify` prints a `missing:` or `changed:` line for each register source that fails its checksum (it prints nothing when clean). `python3 scripts/course_source.py hash "<alias>"` prints a register line for a new source.

## Open PDFs through the helper

Never open a PDF with the Read tool: page rendering needs `pdftoppm`, which is not installed. Use `course_source.py` or plain `python3` with pypdf (never `python3 -I`, which cannot import it). Figure-only pages cannot be checked: say so where it matters.

`<A2>` lookups print numbered content from git at the pin (`971c1f4`, the last pushed A2 revision, not the graded one): `python3 scripts/course_source.py "<A2>/postgres_booking.py"`, or `"<A2>@REV/path"` for another revision. Never open the A2 working tree to cite it, and never write an `<A2>/_internal/...` path in a `CR` row: those files are git-ignored and unversioned, so cite them descriptively.

## Record format

One `CR` row per record, one line:

`| ID | Req | Concept | Course locator (section and PDF page) | Code locator (alias:lines, function) | Support | ClearFolio application / adaptation | Verified |`

- `Support`: `direct`, `partial`, `contradicts` (name the requirement or ADR it contradicts) or `none` (a gap: the locator cell lists the searches run).
- `Verified`: `YYYY-MM-DD read pN[-M]` or `read Lx-y`; `derived-only`; or `not opened (reason)`.
- IDs are flat, max+1, never renumbered. Fix a wrong row in place; never leave two contradictory rows.
- Before adding a row, search for the locator and the concept, and extend the existing row instead of duplicating it.

## Claim labels and miss classes

A claim may not carry a stronger label than its record supports.

| Label | Meaning and what it needs |
| --- | --- |
| `REQ` | An explicit requirement (`CP` row). |
| `TAUGHT` | Explicitly taught: a `read` row with `direct` support. |
| `INTERP` | A reasonable reading of course material: a `read` row with `partial` support. |
| `EXT` | An extension of a taught approach: give the closest verified principle, the unmet behaviour, the alternative considered and the reason. |
| `ENG` | An independent engineering decision: give the alternatives and the reason. |
| `VERIFIED` | Behaviour observed in a test, command or commit. |
| `GAP` | A documented gap. |

Miss classes: (1) incomplete lookup or access, a retrieval failure; (2) an outdated pointer or version; (3) partial or conflicting evidence; (4) no example found in the inspected scope, a `GAP`. "No hit" never means "absent". An unopenable source is `not opened (<reason>)` and never blocks the run.

## Reuse and reopen

Reuse a row without reopening only if all three hold: it is `read`, its source hash is unchanged (`verify` is clean for it), and the new claim stays within what the row states.

Reopen when the hash is missing or changed, the claim goes beyond the row, the row is `derived-only` or `not opened`, the implementation depends on exact code lines, or a reviewer disputes it. Reopen code lines first, then pages. A row found wrong gets a journal `issue` titled `AI correction: CR-nn` with the fault and the fix SHA (a ticket run has a ticket number, so it uses `ai-correction`).

## Gap protocol

When the ladder ends without an original, add a `CR` row with `Support` `none` that lists the searches run (terms, `--src` prefixes, whether `--all` was used), name the closest passage, and label the claim `GAP`. Say in the stage record that the design goes beyond the course, and justify it as `EXT` or `ENG`. Never present a gap as a taught pattern.

## Duties per stage

| Stage | Retrieve | Cite | Record |
| --- | --- | --- | --- |
| Grill (`/grill-with-docs`) | `CP` rows; existing `CR` rows; the original page for any course claim; current code before describing it | `CP`, `CR` and labels in each explanation and recommendation; concepts, alternatives and trade-offs before each question | Accepted decisions as journal `D` entries citing `CP` and `CR`; an ADR when hard to reverse; `GLOSSARY.md`; `docs/accepted-design.md`; new evidence and gaps as `CR` rows; progress in `_internal/final/final-design.md` |
| Spec (`/to-spec`) | Stage record, `D` entries, ADRs, `CR` rows; reopen only per the rules above | Traceability table `CP -> D/ADR -> CR` with labels; requirements, accepted decisions and proposed approaches in separate lists; chapter and section only (the template forbids paths) | The spec issue; a journal `D` entry |
| Tickets (`/to-tickets`) | The spec; `CR` rows for each slice | `## Requirements` (`CP`), `## Decisions` (`D` or ADR), `## Class implementation references` (`CR` ID, inline alias locator, labelled Pattern, Application, Adaptation); each acceptance criterion names its `CP` or definition-of-done item | Issues with native blocking links; new sources added to the register |
| Ticket run (`/implement`) | The ticket's `CR` rows, then code lines, then pages | The `Class alignment` comment | New `CR` rows in the ticket commit; `Class alignment #N`; `issue` entries for conflicts |
| Review (`mattpocock-skills:code-review`) | The diff, ticket, `CR` rows, ADRs; originals when a claim is disputed | Findings cite `CR`, ADR or `CP` | `ai-correction` entries for fixed findings; `issue` entries for disputed rows |
| Report and defense | The coverage index; the `CR` rows for each `CP-22` part | Chapters and sections only; no internal paths in submitted text | Nothing |
| `research` skill | Non-course primary sources (official docs) | Can support `ENG` claims, with URLs; never cited as course evidence | Markdown in `_internal/course/` |
| `/handoff` | Nothing | Nothing | Only a pointer: the durable records are the stage record and the journal |

## Conflicts with accepted decisions

Evidence that conflicts with an accepted ADR or decision never edits it.

- **Grill:** raise it as a question to the owner.
- **Spec or tickets:** log an `issue` entry and ask the owner.
- **Ticket run:** implement the accepted decision if it still meets the requirement, and log an `issue` entry. If it does not, fail the ticket to `ready-for-human`: stop without a `Closes #NN` commit and put the conflict in an issue comment (the driver's existing failure path). Do not pause to ask.

## Headless-safe commands

Follow the headless limits in `AGENTS.md`: one simple command per call from the repo root; search with `git grep`, not a pipe into `grep` or `head`; read files with the Read tool; no `for` loops, no `$(...)` inside quotes, no `VAR=value` prefix. Keep long output down by narrowing `find` with `--src` and by reading only the pages you need.

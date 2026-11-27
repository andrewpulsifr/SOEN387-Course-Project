# Sources

Paths use `<Drive>` for `~/Library/CloudStorage/GoogleDrive-*/My Drive/Concordia Files/5th Year/SOEN387`. Sources are referenced by path and never copied into the repo. Written 2026-11-14; final-phase section added 2026-11-26.

## Final phase (authoritative from 2026-11-26)

Aliases are the ones in `docs/agents/course-sources.sha256`, expanded by `scripts/alignment-checks.sh` and opened with `scripts/course_source.py`. Every row below has a register line, and its hash matched both the Moodle receipt in the sync engine's `state.json` (revision 680; index given) and the catalog section "Assignment 3 and course-project final intake — 2026-11-26" (journal D-0096).

**Authority order (DEC-14):** 1 requirement documents (the outline below and the proposal) › 2 chapter notes › 3 book draft › 4 reference code (provenance unverified; cite with a critical note) › 5 tutorials › 6 slides (finding aid; never cited) › 7 other finding aids (catalog rows, `derived/text/`, search hits, A3 records), never cited.

| Alias path | Rank | Moodle id (receipt index) | Catalog row | Status |
| --- | --- | --- | --- | --- |
| `<KB>/00-course-admin/project/SOEN387_CourseProject_2026.pdf` | 1 | 4721261 (90) | yes, 2026-11-26 intake | **Current outline; the requirement authority for the final phase.** Internal weight conflict logged as a journal issue. |
| `<Milestone>/SOEN 387 Proposal_ Shared Paper Portfolio (1).pdf` | 1 | — (milestone intake) | yes, 2026-11-14 intake | Current; pp2–5 for final-phase promises |
| `<Notes>/chapter8.pdf` | 2 | 4709967 (23) | yes, 2026-11-26 intake | Current. Moved from `<Ch8>` (staging); same hash `d4bc42b0…` |
| `<Notes>/notes_ch9_en.pdf` | 2 | 4722648 (58) | yes, 2026-11-26 intake | Current |
| `<Notes>/SOEN387_Chapter10_EN.pdf` | 2 | 4728057 (84) | yes, 2026-11-26 intake | Current |
| `<Notes>/SOEN387_Chapter11_EN (1).pdf` | 2 | 4730595 (87) | yes, 2026-11-26 intake | Current |
| `<Notes>/book-drafts/Service_Design_BOOK_STUDENT.pdf` | 3 | 4679601 (no receipt; `drive_links` only) | yes, 2026-11-26 intake | Draft. Primary for Ch. 12 (pp139–147), supplementary for Ch. 9–11; notes win on any difference (DEC-13). Every citation carries the caveat: removed from Moodle, last seen 2026-11-17. |
| `<Ref>/chapter9/{demo,payment_provider,storage,worker}.py` | 4 | — | yes (code rows) | Current; limits in plan §5.2 (no refund executed; early commit in `run_once`) |
| `<Ref>/chapter10/{observability,consumer_contract}.py` | 4 | — | yes (code rows) | Current |
| `<Ref>/chapter11/{app,config}.py` | 4 | — | yes (code rows) | Current |
| `<Ref>/chapter12/{rate_limit,circuit_breaker,caching}.py` | 4 | — | yes (code rows) | Current |
| `<KB>/30-tutorials/chapter11-tutor.md` | 5 | 4730598 (88) | yes, 2026-11-26 intake | Current |
| `<KB>/30-tutorials/2026_FALL_SOEN387_Tutorial5.pdf` and `_Ans.pdf` | 5 | 4704090 (51), 4704091 (52) | yes, 2026-11-26 intake | Current |
| `<KB>/30-tutorials/2026_FALL_SOEN387_Tutorial6.pdf` | 5 | 4709580 (53) | yes, 2026-11-26 intake | Current; no answer key exists |
| `<KB>/30-tutorials/2026_FALL_SOEN387_Tutorial7.pdf` | 5 | 4714174 (55) | yes, 2026-11-26 intake | Current; no answer key exists |

**Finding aids, no register line:** the Chapter 8–11 slides (`<KB>/20-lecture-slides/`, Moodle 4709968, 4722641, 4728058, 4730594) and `<Notes>/SOEN387_Review_Ch1-7.pdf` (4721238). There are no standalone Chapter 12 notes or slides as of the 2026-11-26 scan.

**Excluded:** `<KB>/New-Content/chap8-9.pdf` is byte-identical (`d10bc37d…`) to the excluded Python/Flask primer `90-review-needed/chapters-08-09-python-flask.pdf`. Do not cite it.

**Assignment 2 code at the pin.** `<A2>/…` register lines are hashed at `971c1f4`, the last pushed A2 revision (`origin/main`), which matches every existing ClearFolio line citation. It is not the graded revision. All eight `<A2>` lines were confirmed at the pin on 2026-11-26 (`course_source.py "<A2>/path"` prints numbered content). The pin cannot reach git-ignored A2 files.

**A2 process docs** (`_internal/docs/…` in the A2 checkout, cited bare in `workflow-reuse.md` and the stage plan): unversioned and mutable; cite descriptively, never by line. Never write an `<A2>/_internal/…` path in a `CR` row.

## Milestone material (authoritative for the milestone; the outline is superseded for the final phase)

Local folder `~/Desktop/SOEN387_Milestone_Material/`. Drive ingestion status is in the last section.

| File | SHA-256 (first 12) | Authoritative for |
| --- | --- | --- |
| `SOEN387_CourseProject_2026 (4).pdf` | `70f0d9ab7055` | The **current** course project outline: skeleton, technical requirements, checkpoints and weights, rubric, AI rules. |
| `SOEN-387-2262-F_ Project Phase 2 Milstone Booking _ Moodle.pdf` | `5b3d7ca940de` | Demo format, what to have ready, the booked slot (Mon 2026-11-16, 4:20-4:35 PM, ER 1162.00). |
| `SOEN 387 Proposal_ Shared Paper Portfolio (1).pdf` | `8a808bf4f353` | The product contract: six operations, error model, concurrency, auth, finance formulas, week 3/9/12 promises. |
| `SOEN 387 Pitch_ Shared Paper Portfolio (1).pdf` | `6adb05a43659` | The pitch-deck summary of the proposal. Same content, less detail. Where they differ, the proposal wins. |

## Superseded

- `SOEN387_CourseProject_2026 (4).pdf` (Moodle 4657791; Drive copy at `<Drive>/ChatGPT Workspace/00-course-admin/project/versions/4657791/`) is **superseded for the final phase** by outline 4721261 (2026-11-26). It stays the record of milestone scope.
- `<Drive>/SOEN387_CourseProject_2026.pdf` is the September "One-Person" edition of the outline. **Superseded** by the `(4)` file above. Do not cite it.
- The knowledge base also holds older project-brief copies (`<Drive>/ChatGPT Workspace/00-course-admin/project/`). The knowledge base's `context/issues.md` records unresolved conflicts about them. For milestone scope, the `(4)` outline governs.

## Course knowledge base (authoritative for course concepts)

`<Drive>/ChatGPT Workspace/`. Start at `README.md`, then `context/catalog.md` and `AGENTS.md`. Original files outrank the catalog and `derived/text/`.

| Path under `<Drive>/ChatGPT Workspace/` | What it is | Authoritative for |
| --- | --- | --- |
| `10-course-notes/ch02-the-contract-student-notes.pdf` | Chapter 2 notes | Contract, REST, JSON Schema, OpenAPI, contract-first |
| `10-course-notes/SOEN387_Ch3_LectureNotes_student.pdf` | Chapter 3 notes | Idempotency keys, error model, contract evolution |
| `10-course-notes/SOEN387_Ch5_LectureNotes_student.pdf` | Chapter 5 notes | Three layers, domain logic patterns |
| `10-course-notes/versions/4698596/SOEN387_Ch6_LectureNotes_instructor.pdf` | Chapter 6 notes | Persistence patterns, migrations |
| `10-course-notes/chapter7.pdf` | Chapter 7 notes | Transactions, ACID, optimistic and pessimistic locking |
| `20-lecture-slides/` | Companion slides | Summaries only; never override the notes |
| `40-code-examples/EnterpriseApplicationDesign_CodeBase-main/` | Reference code, chapters 1-12 | Pattern implementations. Provenance is pending verification in the catalog. |
| `90-review-needed/chapters-08-09-python-flask.pdf` | Python and Flask primer | **Not** the Chapter 8-9 topic. Excluded; do not cite. |

Chapter 8 notes (`chapter8.pdf`, Moodle activity 4709967) and slides (activity 4709968) are not in the knowledge base yet. Moodle sync staged them at `~/Documents/Codex/Moodle Weekly Sync/staging/SOEN387/4709967/` and `.../4709968/`. Cite them from there until they are ingested.

## Assignment 2 (authoritative for reusable workflow and code shape)

`<Drive>/Assignments/SOEN387-Assignment1/` (the folder is named Assignment1; it holds Assignment 2's work, the Encore seat holds). See `_internal/course/workflow-reuse.md`.

- Code: `compose.yaml`, `migrate.py`, `migrations/`, `idempotency.py`, `postgres_booking.py`, `routes.py`, `services.py`, `contracts/encore-openapi.yaml`, `tests/`
- Process: `_internal/docs/work-journal.md`, `_internal/docs/assignment2-spec.md`, `_internal/docs/assignment2-design.md`, `_internal/docs/class-code-patterns.md`, `_internal/docs/testing-workflow.md`, `_internal/scratch/assignment2-tickets/`, `deliverables/assignment2/`

## Drive ingestion status

The four milestone PDFs are **ingested** (2026-11-14), each with a reviewed outcome:

- `SOEN 387 Pitch_ Shared Paper Portfolio (1).pdf`, `SOEN 387 Proposal_ Shared Paper Portfolio (1).pdf` and `SOEN-387-2262-F_ Project Phase 2 Milstone Booking _ Moodle.pdf` were added to `<Drive>/ChatGPT Workspace/00-course-admin/project/` and verified by Drive readback against their SHA-256 hashes.
- `SOEN387_CourseProject_2026 (4).pdf` already exists in Drive byte-for-byte as `<Drive>/ChatGPT Workspace/00-course-admin/project/versions/4657791/SOEN387_CourseProject_2026.pdf`. It was linked, not uploaded.

The knowledge base catalog (`<Drive>/ChatGPT Workspace/context/catalog.md`) has a new section, "Milestone material intake — 2026-11-14", with the Drive IDs, sizes and hashes. See the journal entry for Stage 1.

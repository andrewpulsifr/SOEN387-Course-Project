# Sources

Paths use `<Drive>` for `~/Library/CloudStorage/GoogleDrive-*/My Drive/Concordia Files/5th Year/SOEN387`. Sources are referenced by path and never copied into the repo. Written 2026-11-14.

## Milestone material (authoritative for this milestone)

Local folder `~/Desktop/SOEN387_Milestone_Material/`. Drive ingestion status is in the last section.

| File | SHA-256 (first 12) | Authoritative for |
| --- | --- | --- |
| `SOEN387_CourseProject_2026 (4).pdf` | `70f0d9ab7055` | The **current** course project outline: skeleton, technical requirements, checkpoints and weights, rubric, AI rules. |
| `SOEN-387-2262-F_ Project Phase 2 Milstone Booking _ Moodle.pdf` | `5b3d7ca940de` | Demo format, what to have ready, the booked slot (Mon 2026-11-16, 4:20-4:35 PM, ER 1162.00). |
| `SOEN 387 Proposal_ Shared Paper Portfolio (1).pdf` | `8a808bf4f353` | The product contract: six operations, error model, concurrency, auth, finance formulas, week 3/9/12 promises. |
| `SOEN 387 Pitch_ Shared Paper Portfolio (1).pdf` | `6adb05a43659` | The pitch-deck summary of the proposal. Same content, less detail. Where they differ, the proposal wins. |

## Superseded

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

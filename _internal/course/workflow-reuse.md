# Workflow reuse from Assignment 2

`<A2>` is `<Drive>/Assignments/SOEN387-Assignment1/` (Assignment 2's Encore seat-hold service). Sources are referenced by path and not copied; reuse means re-deriving the pattern in this repo.

## Carries over

| Item | Where in `<A2>` | Why it carries over | Change for ClearFolio |
| --- | --- | --- | --- |
| Compose file | `compose.yaml` | PostgreSQL 17 with a healthcheck (`pg_isready`), a named volume so data survives restarts, port published on 127.0.0.1 only. Already meets the restart requirement. | Add the Flask API service that waits on the database healthcheck. The milestone needs a one-command `docker compose up` that runs migrations and seeds. Development-only credentials stay in the file; the token secret comes from the environment. |
| Migration runner | `migrate.py`, `migrations/001_*.sql`, `002_*.sql` | Numbered `NNN_name.sql` steps, each applied once in a transaction with its `schema_migrations` ledger row, serialised by a PostgreSQL advisory lock. Satisfies "two ordered migrations". `seed_fresh()` refuses to seed a populated database and refuses fixtures that contain history. | New tables. Migration contents are an open grill decision, now without the outbox. Seeding loads two groups with a member, two approvers and an outsider each, and a portfolio per group. |
| Idempotent command protocol | `idempotency.py` (`execute_idempotently` line 28, `run_command` line 61), `postgres_booking.py` line 254 | The idempotency row is locked and written in the same transaction as the command; same key with other bytes is rejected; recognised aborts (SQLSTATE 40001, 40P01) retry a bounded number of times. | Key scope is `(group, key)`; request identity is the commit body plus the proposal path; the replay returns the stored ledger transaction. |
| Layer split | `routes.py`, `services.py`, `postgres_booking.py`, `booking_domain.py`, `validation.py` | Routes translate HTTP, services hold rules, a repository does SQL. Matches the outline's layers and the Chapter 5-6 pattern. | A route module may not import the data layer; a test checks it (definition of done item 9). The exact module names are an open grill decision. |
| `jsonschema` conformance | `tests/conformance.py`, `tests/run_conformance.py`, `contracts/encore-openapi.yaml` | A live HTTP harness validates responses against the OpenAPI schemas with `jsonschema`; it does not import handlers. `run_conformance.py` prints a header with command, revision, versions and exits non-zero on any failure. | New contract; keep the rule that the harness uses HTTP only. Drop the "preserve original checks byte for byte" constraint, which came from the assignment. |
| Race scripts | `tests/run_races.py`, `tests/test_postgres_races.py`, `deliverables/assignment2/race-run.txt` | Fires simultaneous requests at one resource, prints every response and the final state, exits 0 only if all checks pass. Uses a small start barrier and one API process. | Three cases from the definition of done, plus the unprotected run that reproduces the oversell. |
| Restart evidence | `tests/run_restart.py`, `deliverables/assignment2/restart-run.txt` | One kill and restart showing durable state. | Required unless the owner approves this cut (stage plan section 4); first in the cut order. |
| Ticket shape | `_internal/scratch/assignment2-tickets/issues/*.md`, `README.md` | Each ticket has Parent, Status and source authority, Objective and bounded scope, Story and criteria coverage, Accepted decisions with source references, Acceptance criteria as a checklist, Verification and required evidence, Blocked by, Explicit exclusions. A README gives the breakdown table and build order with blocking edges. | Cite a course chapter in every ticket, take acceptance criteria from stage plan section 4, add `model:sonnet` only with a stated reason. |
| Citation rule | `_internal/docs/class-code-patterns.md` | Before coding, state source and locator, taught pattern, inspected example, proposed application and adaptation; tickets carry a "Class implementation references" section. | Same rule in `AGENTS.md`: say how the pattern is extended or changed. `_internal/course/course-references.md` is the register. |
| Journal and AI log | `_internal/docs/journal-workflow.md`, `_internal/docs/work-journal.md`, `_internal/docs/ai-collaboration-log.md` | An append-only journal feeds the report's AI collaboration log; only student-found corrections count as corrections. | `scripts/journal.py` replaces the manual process; every fixed code-review finding is an `ai-correction` entry. |

## Does not carry over

- Assignment 2's skill-heavy checks (`audit-tests`, `test-suite-curation`, quarantine periods) and the Playwright browser package in `_internal/tools/browser`. They suit a graded assignment, not a one-weekend milestone.
- Hold, Reservation and waitlist domain code, the 24-hour key window and the hold TTL design.
- The Encore OpenAPI file and fixtures (`contracts/`, `tests/fixtures/`).
- SQLite-era Chapter 6 code. Assignment 2 already moved to PostgreSQL.
- Isolation level `REPEATABLE_READ` (`postgres_booking.py` line 69) is a starting point for the grill, not a decision.

## Not yet known

- Whether Assignment 2's code was graded as correct. Treat it as a pattern source and re-read every line before relying on it; the owner must be able to explain each one.

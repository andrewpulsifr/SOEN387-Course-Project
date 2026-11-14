# Project journal

Written only through `scripts/journal.py add`. Do not edit by hand.

## D-0001 · decision · 2026-11-14 18:10

- **Stage:** 0
- **Title:** Stage 0 scaffolding
- **Decision:** Repo, agent files, journal script and ticket driver built per stage plan; settings allow git, gh, docker, pytest, python and in-repo edits with attribution off
- **Reason:** Later stages need the journal and driver working without repair

## D-0002 · decision · 2026-11-14 18:10

- **Stage:** 0
- **Title:** Driver refuses a dirty tree and parks interrupted work
- **Decision:** run-tickets.sh exits 30 on a dirty tree or off main, and on a usage limit saves work to interrupted/N and frees the claim
- **Reason:** Step 7 resets main to the start SHA, which would destroy uncommitted work; exit 30 must not lose an attempt

## I-0001 · issue · 2026-11-14 18:10

- **Stage:** 0
- **Title:** Environment prerequisites
- **Body:** At start claude was 2.1.87 (needs 2.1.139+) and docker info failed; owner updated claude to 2.1.325. Docker Desktop must be running before Stage 4 and check_dod.sh

## D-0003 · decision · 2026-11-14 18:17

- **Stage:** 1
- **Title:** Stage 1 collection: docs written before Drive ingestion
- **Decision:** Wrote docs/sources.md, requirements.md, course-references.md and workflow-reuse.md first; Drive ingestion of the four PDFs runs after, because a complete Drive inventory costs about 8 connector calls per pass and the grill depends only on the docs.
- **Reason:** Critical path is the grill at Stage 2. Ingestion is bookkeeping that needs one fresh inventory per write.

## I-0002 · issue · 2026-11-14 18:17

- **Stage:** 1
- **Title:** Chapter 8 notes and slides not yet in the knowledge base
- **Body:** Moodle activities 4709967 (chapter8.pdf) and 4709968 (slides) are staged by the Moodle sync but held as route_hold from a partial 2026-11-07 scan. docs/course-references.md cites the staged copy. The Ch. 8-9 file under 90-review-needed covers Python and Flask and is excluded.

## I-0003 · issue · 2026-11-14 18:17

- **Stage:** 1
- **Title:** Demo booking page asks for an email one day ahead for online sessions
- **Body:** The booking page says online sessions need an email at least one day before or the team is marked absent. The slot (Mon 2026-11-16, ER 1162.00) is in person; the owner should confirm whether the rule applies. No instructor milestone brief was found; the outline's milestone row is the bar.

## D-0004 · decision · 2026-11-14 18:41

- **Stage:** 1
- **Title:** Stage 1 Drive ingestion complete
- **Decision:** Ingested the four milestone PDFs into the SOEN387 Drive collection: three added to 00-course-admin/project with receipts, the (4) outline linked as an exact existing copy; catalog.md gained a dated intake section
- **Reason:** Owner approved the Drive writes. Each write went plan, fresh Opus review, prewrite, create, readback, receipt. The project route needed a reviewed register-route first because config had no verified record for it. create_file could not read the runtime staging path, so byte-identical copies (hash checked) in the scratchpad were uploaded. catalog.md was appended through the Drive for desktop mirror because the connector cannot edit file content; the original bytes were verified unchanged and Drive keeps the prior revisions.

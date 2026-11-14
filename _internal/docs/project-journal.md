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

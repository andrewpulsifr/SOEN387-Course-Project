# Final phase: grill record

Stage record for the final-phase `/grill-with-docs` (stage plan, "Final grill and spec"). It starts from `main` at `f4dc8b4` on branch `grill/final` and grows one section per settled decision. Input: the grill prep in the project files (`clearfolio-final-prep/01-grill-prep.md`), which lists options only. Nothing below is a decision until the owner states it in the grill thread.

## Record and evidence

| Classification | Meaning and source |
| --- | --- |
| Accepted decisions | Owner answers in the grill, each journaled as a `D` entry citing `CP` and `CR`. |
| Verified facts | Contract, code and source facts checked during the grill, with the command or page that showed them. |
| Open questions | Decisions still on the frontier, in the prep doc's order. |

Accepted decisions not reopened: ADR-0001 to ADR-0006. ADR-0002 already names the worker, outbox and mock provider as Week 12 work, so the final design extends it rather than reopening it.

## Setup (2026-11-27)

- Skills: `grill-with-docs` loads `grilling` and `domain-modeling`; both were followed from the plugin skill files.
- Sources: every `<Notes>`, `<KB>` and `<Ref>` file in `docs/agents/course-sources.sha256` and the proposal were copied from `<Drive>` into the session, and `<A2>` was read at pin `971c1f4` from a fresh clone. `python3 scripts/course_source.py verify` printed nothing (all register hashes match), and the proposal hashes to `8a808bf4…`.
- Findings carried from the prep doc and rechecked:
  1. `Scenario` in `contracts/clearfolio-openapi.yaml` requires `valuationDate`, `dateRange`, `fixtureVersion`, `calculationVersion`, `observationCount` and `units` on every status, so a QUEUED, RUNNING or FAILED scenario must still fill them (raised at Q3 and Q8).
  2. `Scenario.units` already exists as a required constant, while proposal p2 promises that "Version 1 can add an optional metric unit field without changing existing response fields" (CP-32; raised at Q8).
  3. Outline p5 asks for "two or three slides on your product, its architecture, and the hardest problem you solved" (CP-23; raised at the wrap-up).

## Decisions

None yet.

## Open questions

Prep order: Q6 provider deployment and API, Q1 outbox and worker, Q2 crash recovery, Q4 transitions, Q11 feasibility placement, Q3 date alignment, Q5 retry bounds, Q9 stability measure, Q7 worker health, Q10 correlation id, Q8 contract change, Q12 other POST keys, Q13 worker-to-provider identity.

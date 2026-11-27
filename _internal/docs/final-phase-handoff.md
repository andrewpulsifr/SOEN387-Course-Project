# Final-phase source infrastructure: handoff to Codex

Paused 2026-11-26 22:45 EST by the owner's request (Claude usage limit). Claude ran the ClearFolio track (T-C) of the consolidated source-mapping plan through C5. Codex resumes at C6.

## The plan

- Path: `~/.claude/plans/pasted-content-id-eb15-using-floofy-rabin-of-15166a1b-9b56-4c3d-aa41-e8026a65da55.md`
- SHA-256: `70fb2031e54ef8006f0b92a2f131151b39867c1daf9505409209d2679ba76970`. Check it with `shasum -a 256 <path>` before anything else. If it differs, stop and ask the owner.
- Read: §0, §2 (constraints), §4 (DEC-01 to DEC-19), §5.2, §6.3, the C-track C6 and C7 steps and step F in §7, §8, and Appendices C and D. The owner approved the plan in thread T-C on 2026-11-26 (journal D-0095).
- §7A assigns Claude subagents. Codex has none: do every C6 check yourself, in this one session, and where a check needs a fresh or independent agent, say in the result that it ran in the same session.

## Rules

- Commit locally on `main` with small commits, no `Co-Authored-By` and no AI attribution. **Do not push.** The plan asks the owner about a push at C7.5; this overrides the push step in `docs/agents/codex-fallback.md`.
- No GitHub writes: no issues, comments, labels, PRs, branches or worktrees. Never run `scripts/run-tickets.sh` (it claims tickets).
- Edit only the files the plan's §6.2 gives the ClearFolio thread. Read the A2 checkout (`<A2>`) and the course KB (`<KB>`) only; never edit them.
- The journal is written only with `python3 scripts/journal.py add --type {decision|issue|ai-correction}`. There is no ticket, so AI corrections are `issue` entries titled `AI correction: CR-nn` with the fault and fix SHA in the body (plan C7.3).
- Read PDFs only through `python3 scripts/course_source.py` (plain `python3`, never `-I`). Never write the expanded Drive path or an email address in a committed file.
- Follow `AGENTS.md`: test command `python3 -m pytest`; submitted docs keep internal names inside HTML comments.

## Done (Claude, 2026-11-26)

| Step | Commit | Result |
| --- | --- | --- |
| S0-C | `adbf873` | Baseline: 43 targeted tests passed. Journal D-0095 (plan adopted; Q1, Q2, Q4 kept, Q3 superseded by DEC-01) and D-0096 (S1 catalog receipt: postwrite `181d8e4a…`, 39,712 B, append-only against prewrite `320bb2e0…`). |
| C1 (H2) | `bd280a6` | `course_source.py` gains `toc`, `find`, `verify`, `hash` and `<A2>` / `<A2>@REV` reads at pin `971c1f4`; `<KB>` alias. 33 helper tests green; all five C1.4 corpus checks pass. |
| C2 | `e85803d`, `7caad6f` | Register gains the final-phase sources; `sources.md` "Final phase" section makes outline 4721261 the requirement authority; the `(4)` outline is superseded. `verify` prints nothing. |
| C2.2 | `b46a21d` | Journal I-0071: outline weight conflict. |
| C3 | `890363a` | `docs/requirements.md` §10: CP-01 to CP-35 plus CP-22a–i. Owner skimmed and approved; solo founder, README founder name "Andrew Pulsifer". |
| C5 | `411b4f9` | `AGENTS.md` course-sources section, new `docs/agents/course-sources.md`, `class-alignment.md` (5 steps), `codex-fallback.md` runbooks, stage-plan "Final phase" section. 61 targeted tests green. |
| C4(a) | `e0bd12d` | `_internal/course/course-references.md` CR-01 to CR-48 (Ch 2–8 converted, cross-cutting, report/demo rows). |
| C4 corrections | `d2d96d5` | Journal I-0072..I-0074: AI corrections to CR-15, CR-17, CR-19 (fix `e0bd12d`). |
| C4(b) | `34a251d` | CR-49 to CR-74 (Ch 9–12, gap rows CR-72 leases, CR-73 date alignment, CR-74 worker health) and the coverage index (every CP present; CP-20, CP-21, CP-35 requirement-only). 200 lines, no split needed. |
| Pause | (this file) | Journal D-0097. |

Not yet done from C4's "Done when": the full page-existence check was done by the drafting agent only. V1 (below) is the independent check.

## Remaining, in order

1. **C6 verification** (plan §7, C6; trimmed per DEC-12). Keep scratch logs outside the repo.
   - C6.0: write the CP-25 dry-run ticket to a scratch file; publish nothing.
   - V1: grep that every CP is in the coverage index; draw 10 rows with a fixed seed (at least 6 from CR-49 to CR-71) and reopen each original to confirm locator, paraphrase and support class; `verify` clean; 5 hand re-hashes; outline hashes to `778cfd89…`. Fix misses, recheck and journal them.
   - V2: answer the 8 questions in Appendix D.4 starting from `AGENTS.md` (the §8 rule 10 cut to Q1, Q2, Q4, Q6, Q8 is allowed). Rerun Q2 with `ALIGN_DRIVE` pointed at a missing folder: the answer must be "not opened (cannot resolve)".
   - V3-R4 (headless `claude -p`) and V3-R5 (Claude's `code-review` skill) need Claude usage. Skip them and record "not run (Claude usage limit)", unless the owner says otherwise.
   - V4-C1: this Codex session is the read-only Codex check. Run `python3 scripts/course_source.py verify`, `toc "<Notes>/notes_ch9_en.pdf"`, `find "outbox" --src "<Notes>"`, `git grep -n "CP-25" _internal/course/course-references.md` and `python3 -c "import pypdf"`, and give the owner the output.
   - V4-C3: `docker compose up -d --wait db`, then the full `python3 -m pytest` green, `verify` silent, `scripts/package_submission.sh` builds and its tests pass, and `git grep -n -E "GoogleDrive-[^*]"` and `git grep -n "@gmail"` find nothing.
2. **C7 record and hand off** (plan §7, C7). Decision entries: CP register, CR format and authority order, the pin, the book's role, the Codex scope, the verification results with the verified SHA (the S1 receipt is already D-0096). Issue entries: excluded or unidentified files, the open gaps (CR-72..74), the local `code-review` plugin edit (sub-agents pinned to Sonnet; report, don't change), the DEC-19 follow-ups (below), and the plan corrections below. Add the open gap questions and the next command (the final `/grill-with-docs`) to the stage-plan "Final phase" section. Then ask the owner whether to push (C7.5).
3. **F final cross-check** (plan §7, F) once `<A2>/_internal/docs/assignment3/handoff.md` contains `Checkpoint A7-done`. Compare the shared locators, audit ownership (the `catalog.md` hash must still be `181d8e4a…`), and report one line per item.

## Open issues to carry

- **Outline weight conflict** (I-0071): Milestone is 10% in the table and §7 but 5% in the total line. Needs an instructor answer.
- **DEC-19 follow-ups** (not yet journaled; do it in C7): the KB `README.md` has stale routes at lines 3, 13–15 and 48 (it still calls the Ch 8–9 document the Python/Flask primer), and `context/issues.md` OPEN-003 and OPEN-005 need dated status notes. These are owner actions; the plan forbids editing the KB.
- **Plan §5.2 corrections** found in C4(b): Listing 9.2 runs pp12–13 and Listing 9.3 runs pp13–15 (`enqueue` and `__exit__` on p15).
- **A3 record differences** for step F (the A3 thread owns those records): E-012 leaves provider-in-readiness open, but Ch 11 notes p10 (worked answers 11.4(c), 11.5) keep the provider out of readiness; E-014 says jittered backoff is only referenced back to Ch 3, but `<Ref>/chapter7/service.py` L66–88 implements bounded jittered backoff (jitter at L85).
- **Ch 9 internal inconsistency** (recorded in CR-55): the p8 failure table marks the reservation `needs_refund`, while `worker.py` L76 marks the outbox entry.
- `course_source.py "<pdf>" N M` prints pages N and M, not the range between them (original behaviour, kept byte-compatible).
- CP-21 and CP-35 are `partial` with no course row; they are requirement-only by design.

## Prompt for a fresh Codex session (Course_Project project, root `~/Desktop/SOEN387_Cours_Project`)

```text
Use Codex. Resume the ClearFolio final-phase source-infrastructure work from
_internal/docs/final-phase-handoff.md. Read that file first, then AGENTS.md, then the plan it names
(check the SHA-256 first and stop if it differs). Run the remaining steps in order: C6 verification
(skip V3-R4 and V3-R5 as the handoff says), C7 record and hand off, and F once the A7-done checkpoint
exists. Commit locally on main with no AI attribution. Do not push, and make no GitHub writes.
Write the journal only through scripts/journal.py. Stop and ask me at C7.5 (push) and whenever the
plan, the repo docs and the evidence disagree.
```

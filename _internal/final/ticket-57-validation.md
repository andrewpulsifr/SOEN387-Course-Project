# Ticket #57 validation

Starting point: clean existing `main` at
`0bf4ae4d62be612268cb84f1b4a2c56f008fa3c7`. GitHub showed #54, #55 and #56
CLOSED, and the native dependency summary had zero open blockers. #57 was
claimed exactly once; its five-line Class alignment comment preceded the one
delegated rehearsal/docs CLI session. Owner preflight was already complete.
No worktree or other ticket was claimed.

## One archive rehearsal

The delegated invocation used `codex exec --approve-for-me -m gpt-6.1-sol
-c model_reasoning_effort=medium -c sandbox_workspace_write.network_access=true`
with its final response at `/tmp/clearfolio57-delegate-result.md`. It made no
commits, journal entries or GitHub calls. Changes were limited to README,
workspace-demo, requirements section 10, and final-demo Markdown/HTML/DOCX.

`sh scripts/package_submission.sh` ran once at the starting SHA, exit 0.
Archive SHA256: `c02ab605a5890bf2ad00e26cbddbadf4cb05e395c0a6458ecf0a23342fa82e95`.
The extraction and retained logs are at
`/tmp/clearfolio-57-grader-r897jpcz/clearfolio` and its parent directory.
`COMPOSE_PROJECT_NAME=cf57-grader-r897jpcz`, an absolute `COMPOSE_FILE`, and
`COMPOSE_ENV_FILES` were inherited by every rehearsal subprocess. Before any
volume reset, the resolved volume was checked as
`cf57-grader-r897jpcz_clearfolio-postgres`.

The extracted README commands ran in order: copy `.env.example`,
`docker compose down -v`, `docker compose up -d --build --wait`, the two
health curls, and `docker compose ps`. The first build failed updating Buildx
activity inside the sandbox. The same archive startup continued on the host;
both health endpoints returned 200 and all four services were healthy.
`python3 scripts/check_dod.py` ran exactly once, exit 0:

| DoD | Actual result |
| --- | --- |
| 1 protected races | PASS: 12 passed, 1001 deselected |
| 2 unsafe control | PASS: 3 passed, 1010 deselected |
| 3 idempotency | PASS: 35 passed, 978 deselected |
| 4 authorization | PASS: 98 passed, 915 deselected |
| 5 conformance | PASS: 121 passed, 892 deselected; live 70 exercised, 25 exempt, 0 untested |
| 6 risk oracle | PASS: 20 passed, 993 deselected |
| 7 migration and durability | PASS: 13 passed, 1000 deselected; standalone restart passed |
| 8 debug and errors | PASS: 101 passed, 912 deselected |
| 9 layering | PASS: 15 passed, 998 deselected |
| 10 clean Compose | PASS: 12 passed, 1001 deselected |

The extracted tree has no `.git`, so the script printed `Commit: unknown`.
The source SHA and archive hash above identify the actual runtime. Exact
commands/exits are in `commands.json`; test output in `dod.log`; startup,
cleanup, restoration and rendered-edition evidence remain in that directory.
No second archive rehearsal was run. No startup code/config defect was found.

The disposable containers/network/volume were removed. Ordinary test PostgreSQL
`92537afc2f05` alone was stopped temporarily for 5432 and restored healthy.
Parent independently confirmed it healthy on 5432 before the full suite.
Presenter API `61cb81742abb`, worker `b4314d50dd01`, database `877b18d361a0`,
provider `14641f176c76` and operator `1c13a721bf9f` retained their original IDs
and seven-hour uptime. Presenter volumes were not reset.

## Documentation and friction

README now describes deployed final behavior, shipped quick links, bearer-token
usage versus demo sign-in, and project-scoped volumes. The shipped guide
distinguishes clean CAD100/A1/v0 from seeded CAD90/A1/C1/v1. The learning guide
follows all 15 runner cues: BUY 1 C analysis, revision SELL 1 A, final
CAD190/C1/v2. Toolkit HTML/DOCX regeneration completed; the delegate rendered
and inspected all six Word pages.

Friction retained (no more than 20 lines):

1. Buildx sandbox activity write failed; authorized host continuation succeeded.
2. Default 5432 was occupied by ordinary test PostgreSQL; it was restored.
3. Default Python lacked python-docx; a disposable venv completed export.
4. Toolkit `--help` is unsupported; documented commands succeeded.
5. Stale milestone/Apply/sign-in/volume wording was corrected.
6. Archive DoD cannot discover a Git SHA; source/hash recorded separately.
7. An excluded test reference in CP-14 was moved into an HTML comment.
8. Local PyCharm MCP initialization failed; shell work was unaffected.
9. Parent Git staging hit sandbox index-lock denial; host Git succeeded.

I-0169 through I-0171 record actual environment failures. No automatic approval
review rejection occurred.

Only CP-14 and CP-30 were raised, with the observed startup and DoD script as
evidence. Flagged scoped rows remain conservative: CP-22i (final PDF inclusion),
CP-23 (timed human presentation/defense), CP-29 (combined failure and continued
service witness), CP-33 (human presentation evidence). Other rows retain their
baseline assessment; these are evidence gaps, not newly observed runtime failures.
Report, final tag and final submission packaging remain outside #57.

Delegate package check: `python3 -m pytest -q tests/test_submission_package.py`
passed **5 tests in 0.24s** against the starting HEAD. Its separate working-doc
check resolved **58 file references** against the same rehearsal archive.
The parent committed the docs before repeating package tests so the normal
archive test covers the actual revised submitted documents.

## Independent reviews and final verification

Both independent CLI reviews completed with exit 0, using explicit
`-m gpt-6.1-sol -c 'review_model="gpt-6.1-sol"'
-c model_reasoning_effort=high -s read-only review -`. Inspection was limited
to the repository and the named code-review skill. The fixed base was the
starting SHA; the review included the committed documentation and this record.

Standards verdict: “PASS, with no documented-standard violations or actionable
Fowler-baseline smells found.” Spec verdict: “No Spec-axis findings”; no
actionable omissions, scope creep or incorrect implementation. Each axis has
zero findings; none needed rejection or a review fix. Exact verdicts and CLI
logs are `/tmp/clearfolio57-standards.md`, `/tmp/clearfolio57-spec.md` and their
matching `.log` files. The existing PyCharm MCP warning did not prevent either
completed review.

X-0128 records the precommit submission-link self-review correction, fixed in
`17a4a81`. D-0214 is the required **Class alignment #57** entry, recorded after
both reviews. Parent package tests against `17a4a81` passed **5 tests in 0.22s**.

The parent full host run `python3 -m pytest` passed **1,079 tests in 524.99s
(0:08:44)**, exit 0. Exact output is retained at
`/tmp/clearfolio57-full-suite.log`. It ran after ordinary test PostgreSQL was
restored and after the shipped docs were committed. No runtime/config/test
changes were needed. Only this validation record and the correction/alignment
journal entries remained for the closing commit.

The full diff from the pinned starting SHA passed `git diff --check`.
Origin/main was checked with `git ls-remote` and still matched the starting SHA.
The final publication gate checks a clean committed tree, the closing message,
the alignment comment/journal, then pushes main and verifies #57 CLOSED.
The publication SHA and GitHub result are reported to the owner after that gate.

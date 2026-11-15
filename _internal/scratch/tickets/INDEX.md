# Ticket drafts (published as #2 to #20 on 2026-11-14)

Published in file order as sub-issues of #1, label `ready-for-agent`, native blocking edges: file nn is issue #(nn+1). The issues are the source of truth now; these drafts keep the `#Tnn` form.

**Issue references.** Bodies write `#Tnn` for "file nn". At publish time, confirm the next free issue number is #2 and create the files in order, so file nn becomes issue #(nn+1). Then replace every `#Tnn` with that real number before creating each issue (forward references included). Abort if the numbering does not line up.

| File | Ref | Title | Blocked by (file) | Extra label |
|---|---|---|---|---|
| 01 | #T01 | OpenAPI contract and contract-test helper | none |  |
| 02 | #T02 | Flask skeleton, Compose stack and README | 01 |  |
| 03 | #T03 | Layering test with planted-violation self-test | 02 | model:sonnet |
| 04 | #T04 | Ordered migrations and database test fixture | 02 |  |
| 05 | #T05 | First-start seed and readiness | 04 |  |
| 06 | #T06 | Bearer auth and portfolio read | 05 |  |
| 07 | #T07 | Fixture and trade rules | 02 |  |
| 08 | #T08 | Risk calculation against the oracle | 07 |  |
| 09 | #T09 | Proposal draft and read | 06, 07 |  |
| 10 | #T10 | Scenario request and status | 08, 09 |  |
| 11 | #T11 | Proposal commit | 10 |  |
| 12 | #T12 | Race harness and reproduced oversell | 11 |  |
| 13 | #T13 | Durable idempotency on commit | 11 |  |
| 14 | #T14 | Row lock, deadlock retry and protected race cases | 12, 13 |  |
| 15 | #T15 | Live conformance harness | 12, 13 |  |
| 16 | #T16 | Hostile input and debug off | 11 |  |
| 17 | #T17 | Restart durability run | 12 | model:sonnet |
| 18 | #T18 | Swagger UI bundled locally | 02 | model:sonnet |
| 19 | #T19 | Definition-of-done check script | 03, 14, 15, 16, 17, 18 | model:sonnet |

**Merges from the reviewed 21.** Old 02 + 04 became 02 (skeleton, Compose, README). Old 07 + 08 became 06 (token verification + portfolio read). The layering test stays its own early ticket (journal D-0032). The 21-ticket set is backed up outside the repo.

**Every body has:** a **Class implementation references** section (source and locator, pattern and example to inspect, application, adaptation or gap) using the aliases in `docs/agents/course-sources.sha256`; `model:sonnet` tickets state their reason under Parent.

**Standing rules** (in every body): host `python3 -m pytest` and a pinned `requirements.txt` installed into the host interpreter; `dodN` markers from 02 on; leave the Compose database up from 04 on; migrations edited in place, never a third, on 09–14. Ticket runs also follow `docs/agents/class-alignment.md`.

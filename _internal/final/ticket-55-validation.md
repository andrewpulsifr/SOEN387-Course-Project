# Ticket #55 validation

Base commit `8c5749368f90b9f4da0510bd3f34914cb5037346`. The
[ticket](https://github.com/andrewpulsifr/SOEN387-Course-Project/issues/55)
belongs to #53. The class-alignment comment cites CR-56 and CR-57 and was posted
before coding. D-0212 records alignment with D-0206 and ADR-0009.

## Presenter command

Use the same `CLEARFOLIO_DEMO_PASSCODES` as the launcher. After preparing the
demo images and launching the fresh demo, run
`python3 _internal/final/demo/seed_demo.py` from the checkout. The default
addresses are 127.0.0.1:8387 for the workspace and 127.0.0.1:8388 for the
operator browser. The command starts the existing operator helper and prints
the seven workspace links and its operator link.

## Live verification

`python3 -m pytest -q _internal/final/demo/test_seed_demo.py` passed in 20.01
seconds. It built the demo images, ran `scripts/demo.py --fresh` on a unique
demo project with free loopback ports, and exercised the seed command against
the real API, worker, database and provider. The disposable project left the
running presenter stack available. The same test failed before implementation.

| Check | Observed result |
| --- | --- |
| Group 1 commit | BUY 1 C first. Persisted receipt read back from the API. Portfolio CAD90, A×1 and C×1, v1, one ledger row |
| Four active examples | Unreviewed BUY 1 C, revision-2 BUY 3 C with an outstanding change request, approved SELL 1 C with a v1 analysis, and READY BUY 4 C |
| Live walkthrough terms | Current v1 can analyze BUY 1 C as CAD80, A×1 and C×2, then can apply SELL 1 A after revision as CAD190 and C×1. The approved SELL 1 C was verified without applying it |
| Ordinary FAILED | Keyed malformed snapshot, `PRICE_DATA_INVALID`, one confirmed void without charge and unchanged assets and ledger |
| Dead letter | Three keyed capture 503s and three keyed void 503s. `CAPTURE_UNRESOLVED`, unchanged assets and ledger, and **Needs review** visible in Chromium |
| Freshness guard | Second run refused the populated project, printed a reset command scoped to that exact project and its ports, and left the existing operator rows intact |

The first implemented run found a connection-close race during operator
startup. The seed now waits for its operator read before creating proposals.
The focused worker-recovery and Compose tests passed all 31 cases.

## Standards review

GPT-6.1-Sol at high effort in the read-only CLI sandbox found that the
freshness refusal suggested a reset of the default project. Commit `61a84d1`
keeps the selected project and published ports in the reset guidance and adds
a regression check. X-0119 records the correction.

Self-review found that the failure checks compared only ledger counts.
Commit `34eb768` compares complete ledger rows. X-0120 records the correction.
The final live run above passed with both fixes.

## Spec review

GPT-6.1-Sol at high effort in the read-only CLI sandbox found no missing,
incorrect or extra scope against the supplied issue criteria and design.

## Full suite

`python3 -m pytest` on the host passed all 1,079 tests in 6 minutes 45 seconds.

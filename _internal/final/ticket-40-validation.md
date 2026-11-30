# Ticket #40 validation

Spec: GitHub issue #40, **Inspect provider evidence and record operator findings**.
Review base: `cff5ad291b49e59892c63b609e1ce4ad244169a5`.

## Verification

| Command | Result |
| --- | --- |
| `python3 -m pytest` | 963 passed, 0 skipped, 298.12 seconds; real PostgreSQL, Chromium and disposable Compose checks |
| `python3 -m pytest tests/test_provider_inspection.py tests/test_price_provider.py tests/test_price_provider_controls.py tests/test_capture_recovery.py -q` | 79 passed, 0 skipped |
| `python3 -m pytest tests/test_operator_findings.py -q` | 27 passed, 0 skipped |
| `python3 _internal/final/check_ticket40.py` | 8 acceptance groups passed, 0 skipped; disposable project removed |
| `git diff --check` | Passed |

Test-first evidence: the seven new inspection cases failed on missing evidence
fields before implementation. Operator tests initially failed collection because
the new modules did not exist. Four invalid-credential cases failed before the
adapter rejected unsafe header values without echoing them.

The sandbox initially denied process inventory, Chromium startup and Docker
access. Required tests ran outside the sandbox without skips. The first review
CLI attempts failed on an unavailable configured model; both reviews completed
with an available model. These environment failures are in journal issues
I-0121–I-0123. Intermediate runs during implementation were superseded by the
complete green run above.

## Acceptance evidence

`ticket-40-live.json` contains sanitized findings and complete before/after
outbox snapshots from the manually invoked Compose harness. It uses only
`.env.example` values and a unique disposable project, never edits `.env`, and
removes only that project's containers and volumes. The main project remains.

1. Read-only inspection returns the live hold, matching capture key/outcome and
   current-process charge count. The database remains unchanged by inspection.
2. Capture followed by lost replies and exhausted void attempts produces a
   `CAPTURE_UNRESOLVED` dead letter; recording confirms the committed capture.
3. A live voided hold produces a confirmed uncharged finding. Expiry is also
   covered by the PostgreSQL/provider tests.
4. Restarting the provider erases live evidence. A new observation of the earlier
   captured scenario records UNKNOWN with required human follow-up and a changed
   process ID, retaining the earlier confirmed finding.
5. Original dead-letter reason, processing/void counts, outbox scheduling and
   FAILED scenario remain unchanged. Worker tests verify no automatic retry and
   unchanged member-visible failure.
6. PostgreSQL restart preserves the observations and their metadata/history.
7. A fresh scenario key can incur a distinct charge while the earlier dead letter
   remains unresolved.
8. Provider credentials are absent from retained evidence and live logs.

Credential-isolation tests cover data-plan/control rejection at inspection,
inspection rejection at every business mutation and fault control, and controls
remaining armed across reads. Expiry inspection leaves provider state unchanged.
Concurrent PostgreSQL recordings retain both findings. Redirects, oversized or
malformed responses and authentication failures produce no finding.

## Standards review

Standards-only review of the complete diff covering commits 32873bf and 39faf24
found no actionable documented-standard violations or Fowler-baseline smells.
Tests were not run; Spec-axis correctness and pending final workflow steps were
not evaluated.

## Spec review

No actionable Spec-axis findings for issue #40. Reviewed commits 32873bf and
39faf24, the complete diff, relevant existing code, ADR-0008/0009 and retained
Compose evidence. Credential isolation, evidence classification, durable finding
history, preserved failures and counts, required follow-up and documented restart
limits match the spec. Tests were not run, as requested.

Both reviews used separate read-only `codex exec review` processes against START.
The final self-review also checked every acceptance criterion, course claims,
layering, submission boundaries, readability and operator instructions, with no
actionable findings. No review fixes or correction entries were needed. Final
journal/evidence additions and the closing message are folded into the unpushed
second commit; the earlier commit is preserved. Class alignment is D-0171.

## Limits

The provider is a single process with volatile evidence. Its count describes
only that process; missing evidence after restart cannot exonerate an earlier
capture. Operator names are trusted local audit labels. Recording never repairs
or retries a scenario. Unknown cases require human follow-up, and a fresh
scenario can incur another charge.

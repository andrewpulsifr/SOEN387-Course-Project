# Demo sign-in verification (#46)

The bounded spec is issue #46 under #45. Review base:
`01d83b0d90945ad2ade168a855e51a0c56a14c79`. Implementation candidate:
`dc30bb4`; browser regression follow-ups: `b760f4e` and `5464617`.

The existing Class alignment comment was reused. Chapter 8 §8.4 PDF pp5–6
and Chapter 11 §11.2 PDF pp2–3 were reopened through `course_source.py`;
`python3 scripts/course_source.py verify` completed with no warnings.
ADR-0011 and D-0181 record the demo-only exception to ADR-0004. D-0182 records
class alignment after review; X-0083–X-0087 record the self-review corrections.

## HTTP and browser evidence

- Final `python3 -m pytest`: **998 passed, 0 skipped**, in 322.23 seconds.
  This includes real PostgreSQL, Chromium, the packaged offline demo and the
  archive boundary. D-0183 records completion. The preceding full run's one
  evidence assertion failure (997 passed) was fixed in `5464617` and X-0087.
- Red: the new HTTP session tests first failed 10 cases against the previous
  all-account bootstrap, with 2 existing-boundary cases passing.
- Real HTTP conformance: `python3 tests/run_conformance.py` passed with
  `exercised=54, exempt=17, untested=0`. Exemptions are the existing named
  infrastructure failures, with no exemption added for demo operations.
- Targeted session/workspace/log/boundary checks passed 29 tests, with no
  skips. Packaging and migrated workspace checks passed 10 tests. The final
  Swagger bearer and scenario checks passed 2 tests.
- Chromium uses independent browser contexts for author and reviewer. It
  checks bad credentials and recovery, home-group Portfolio values, identity
  display, reload, logout that preserves the other profile, real server
  expiry and sign-in again, and delayed denials across a new session.
- The existing packaged offline rehearsal now credential-checks each needed
  account rather than consuming an all-account token response. It preserves
  approval, author Apply, stale recovery, saved scenario reads after relaunch,
  loopback bindings, offline image reuse, narrow layouts and zero external
  browser requests. Signed-out bootstrap 401s are expected.
- Visual inspection of the 390 px expired-session screenshot confirmed that
  context controls and protected workspace are hidden, the sign-in form fits,
  and the focused passcode field has a visible outline. No credentials were
  saved in evidence or screenshots.

The disposable `clearfolio-ticket46` project uses `.env.example` values for
the real database and live checks. The ordinary `.env` was never edited.
Launcher tests create and tear down their own `clearfolio-demo-test-*`
projects. The main project volumes are never removed.
The `clearfolio-ticket46` containers, network and its own database volume
were removed successfully after the final green suite.

## Two-axis review

Both axes ran independently through the authorized `codex exec review`,
against the complete diff from START through the final implementation candidate.

- Standards: no actionable documented-standard violations or qualifying
  smell findings.
- Spec: no actionable defects against the supplied verbatim issue #46.

The read-only reviewers could not reach GitHub or the original PDFs. The
Spec axis received the exact fetched child issue; the implementation review
had already read parent #45, opened both original passages and verified the
registered hashes. Tests were run separately against real PostgreSQL and
Chromium. I-0135–I-0138 record the environment failures and workarounds.

The final closing commit changes supporting journal/evidence only. Demo
passcodes must be supplied through launcher environment configuration;
issued bearers and copied signed-session cookies retain their fixed expiry
after logout, as documented in ADR-0011.

## Changed paths

```text
.env.example
GLOSSARY.md
README.md
_internal/docs/project-journal.md
_internal/frontend/evidence/demo-sign-in-46.md
clearfolio/app.py
clearfolio/auth.py
clearfolio/routes/workspace.py
clearfolio/services/demo.py
compose.demo.yaml
contracts/clearfolio-openapi.yaml
docs/adr/0011-demo-sign-in-and-session-isolation.md
docs/control-inventory.md
frontend/index.html
frontend/workspace.css
frontend/workspace.js
scripts/demo.py
tests/conformance.py
tests/conftest.py
tests/demo_browser.py
tests/test_browser_analysis.py
tests/test_browser_commit.py
tests/test_browser_history.py
tests/test_browser_proposals.py
tests/test_browser_reviews.py
tests/test_browser_scenario.py
tests/test_browser_sign_in.py
tests/test_browser_stale.py
tests/test_browser_swagger.py
tests/test_browser_workspace.py
tests/test_conformance.py
tests/test_demo_launcher.py
tests/test_demo_session.py
tests/test_frontend_boundary.py
tests/test_workspace.py
```

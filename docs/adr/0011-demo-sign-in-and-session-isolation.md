# Credential-checked sign-in only in the loopback demo

Accepted for workspace follow-up #46 (CP-01, CP-04, CP-09, CP-10, CP-13,
CP-16, CP-18 and CP-20). This supersedes ADR-0004's no-login-endpoint rule
only when explicit local demo mode is enabled. Ordinary deployments retain
the development mint CLI and verified bearer boundary unchanged.

**ENG.** Replace the unauthenticated all-account bootstrap with a configured
seeded username/passcode check and a one-account expiring session. A plain
profile selector cannot demonstrate separate author and reviewer identities.
Production account infrastructure would exceed the offline demo's scope.
Passcodes come from launcher environment configuration, never a committed
default. Unknown accounts and incomplete secret configuration fail startup.
The launcher generates separate random token and session signing secrets.

**ENG.** A signed session cookie carries one verified seeded subject and a
fixed expiry, at most one hour. It is host-only, HttpOnly, SameSite=Strict,
scoped to `/demo`, and intentionally usable over local HTTP. The demo is
published only on 127.0.0.1; HTTP guards also require a loopback Host and
reject foreign Origin headers. This is local demo infrastructure, not a
production login or a substitute for HTTPS. No cookie authorizes a domain
request. The no-store bootstrap exposes only that session's account and its
ordinary bearer, bounded by the same expiry. The browser holds the bearer
in memory, clears the passcode after submission, and closes protected views
on sign-out or expiry. Separate browser profiles have separate cookie jars.
Tabs in one profile share its session; use separate profiles for the demo.

**ENG.** Sign-out clears the cookie and the page's bearer. An already issued
bearer, or a copied session cookie, is not centrally revoked; it expires at
its fixed deadline. Relaunch rotates both secrets and invalidates both.
Server-side session storage and revocation are deferred because this is a
bounded local demonstration. Saved proposal IDs and frozen command attempts
are lookup/retry aids, carry no credentials and confer no permission.

**TAUGHT.** Chapter 8, §8.4, PDF pp5–6 (CR-24) requires signature, algorithm,
issuer, audience and expiry checks on every bearer request. Chapter 11,
§11.2, PDF pp2–3 (CR-64) puts required secrets in environment configuration
and hides them from logs. **ENG.** The session design is a local extension;
these chapters do not prescribe this credential flow. ADR-0004's current
database authorization, ADR-0005 and ADR-0010's authorization before recorded
replay, ADR-0006's freshness checks, and ADR-0009's worker guarantees remain.

**VERIFIED.** Public HTTP and real Chromium tests cover bad credentials,
single-account bootstrap, independent profiles, logout, expiry and recovery,
ordinary-service denial, loopback/Origin guards, and absence of credentials
from DOM/storage. The packaged demo rehearsal uses credential checks for
each needed account, with no all-account token response.

<!-- D-0178, D-0181 and I-0134. -->

# Read-only current-allocation historical analysis

## Decision

Add authenticated `GET /groups/{g}/portfolio/history` with a nested `snapshot`
(the unchanged Portfolio shape), fixture version, valuation date, date range,
observation count and one Portfolio history series. The service loads current
membership, cash, holdings and version in the existing read-only REPEATABLE READ
transaction, then calculates from those copied inputs and the process's configured
packaged fixture. It uses the same pure risk and history functions as scenarios.
No job, outbox entry, provider request, charge or ledger write occurs.

The browser replaces cash, holdings, version and charts from that one response.
It clears them during refresh and rejects obsolete context/refresh generations,
even when cancellation cannot stop delivery. Apply triggers the same refresh.
This avoids joining separately fetched holdings and chart results by timing.
The alternative of client-side calculation would duplicate financial rules;
an async scenario would introduce a provider charge for a local read.

## Method and limits

Value current whole-share holdings at the fixture's final synthetic CAD prices.
Divide each security value by total value including cash; cash returns zero.
Apply those fixed weights to each of the fixture's 60 aligned daily returns.
This implies hypothetical daily rebalancing of fractional analytical positions
without costs. Growth starts at 100 and compounds the weighted daily returns.
For a zero-cash empty Portfolio, total value is zero and weights are undefined.
Return the snapshot and provenance with `history: null` and
`unavailableReason: ZERO_PORTFOLIO_VALUE`; keep its summary/Holdings readable
and explain why the chart is unavailable. Do not invent a flat return series.
Rolling volatility is sample standard deviation of exactly 20 trailing returns
(denominator 19), in daily decimals, not annualized. The first 20 price dates
have null rolling values; later zero is a real observation. Dates include
weekends, so 20 observations are not 20 trading sessions. This illustrates the
current allocation, not recorded portfolio performance, buy-and-hold returns or
a forecast. Fixture configuration is chosen at process startup.

## Relationship to prior decisions

This extends ADR-0006's consistent-snapshot read and adds a dedicated projection;
it does not supersede its scenario freshness check or any approval rule.
ADR-0011, ADR-0012 and ADR-0013 already record the demo sign-in, shared Write and
revision supersessions required by the workspace follow-up. Existing Portfolio
responses, legacy READY results without history, immutable saved scenario
evidence and ADR-0009 worker guarantees remain intact. A current-allocation
read cannot supply missing history for an older scenario or enable Apply.
<!-- D-0178, I-0134; successor pointer recorded through scripts/journal.py. -->

## Verification and course alignment

TAUGHT: Chapter 5 §5.3, PDF pp4–5, separates protocol translation from domain
rules and data access. Chapter 10 §10.2, PDF pp2–3, tests domain rules and public
HTTP promises at their interfaces. ENG: the financial model, dedicated read,
snapshot pairing and chart presentation are project decisions. Public HTTP
tests compare both configured fixtures with independent rational/literal
expectations including cash; a concurrent-write test checks snapshot integrity.
Chromium exercises one-series keyboard/pointer inspection, warm-up gaps,
narrow layout, Apply refresh, malformed/failed reads and obsolete delivery.
Zero-value HTTP and Chromium regressions preserve snapshot access and recover
to an all-cash chart after the Portfolio gains positive value.
<!-- Verified CR-08 and CR-63; no new course claims. -->

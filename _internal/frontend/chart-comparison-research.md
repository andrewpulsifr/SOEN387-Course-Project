# Useful historical comparison charts

Research and a separate visual trial requested by the owner on 2026-11-15 after rejecting the raw daily-return chart. The owner subsequently accepted the historical-comparison scope and fixed-weight model and authorized consolidation. `frontend-design.md` is the canonical accepted record; this document retains the research and prototype evidence. The service, production fixture and OpenAPI file have not been changed.

## Recommendation

Use two aligned views of the same current/proposed historical allocation comparison:

1. **Hypothetical growth of 100.** Both allocations begin at an index of 100. Geometrically chain each allocation's fixed-weight daily returns. This shows cumulative return differences, declines and recovery through the same history.
2. **Rolling 20-observation daily volatility.** Calculate the sample standard deviation of the latest 20 portfolio returns. This shows whether the proposed allocation has lower or higher variability in different periods. The first 19 return observations are unavailable, not zero. Keep daily-decimal units and distinguish this from the existing 60-observation summary volatility.

Both plots use identical dates and the same underlying security prices. Only the allocation changes. Stable scales, direct metric/unit labels, current/proposed identity and grouped date/value inspection make the comparison readable. Do not use a second Y axis to mix value and volatility in one plot.

These methods are supported by the primary documentation for [geometrically chained cumulative returns](https://search.r-project.org/CRAN/refmans/PerformanceAnalytics/html/chart.CumReturns.html) and [rolling performance measures](https://search.r-project.org/CRAN/refmans/PerformanceAnalytics/html/chart.RollingPerformance.html). The paired layout and 20-observation window are this project's design recommendations.

## Meaning and limitation

The existing risk engine applies final valuation-date weights to every historical daily observation. Chaining those returns describes a hypothetical allocation kept at constant weights each day, with fractional analytical positions and no costs. It is not a replay of the whole-share ledger after committing a trade once and holding the resulting shares. A static-share simulation would let weights drift and would be a different model. See the [portfolio-return methodology's rebalancing distinction](https://search.r-project.org/CRAN/refmans/PerformanceAnalytics/html/Return.portfolio.html).

Label the views as a hypothetical historical comparison. Show both losses and gains, and allow the proposed allocation to have lower returns or higher volatility. The plots are not predictions of improvement.

## Why the existing fixture does not work for this visual

`prices-v1.json` deliberately alternates A and B prices so the oracle is easy to derive by hand. Group 1's BUY 1 B example produces repeating current returns of 0.05/-0.04545455 and proposed returns of 0/0.01010101. Every 20-observation window therefore has the same volatility. Compounding the pattern produces mechanical gains rather than a useful illustration of changing conditions.

Smoothing that line or changing the chart style cannot add information that is absent from the data. Keep this fixture as the arithmetic oracle instead of replacing it to make a chart look interesting.

## Separate preview data

The visual trial uses a separately named `prices-illustrative-v2-preview` fixture outside the repository's service fixtures. It is an illustrative synthetic path, not observed market data or a calibrated financial model. Its generator retains the first path from fixed seed 387, with predeclared calm, decline and recovery regimes and imperfectly correlated security shocks. It was not repeatedly regenerated to select a favorable result.

It keeps the same 61 dates, positive cent-exact CAD prices and final prices A100/B100/C10. Current weights are A50%/cash50%; proposed weights are A50%/B50%. Both use the same prices. The current allocation has the higher daily return in 25 of 60 observations, so the example does not enforce a proposed winner on every day.

In this illustrative path, the end indices are 102.036755 current and 104.125265 proposed. The full-window daily sample volatilities are 0.0101134934 and 0.0074432226. Last-20-observation volatility is different: 0.0071130861 and 0.0054607466. The separate labels must preserve this distinction.

The generated fixture passes `load_fixture(path)`. Independently constructed daily returns have means and sample volatilities matching the existing pure risk engine within 1e-12. Static chart validation passes for two payloads. Browser inspection exercised all four series toggles, keyboard toggling, both method descriptions, grouped date/value inspection and stable plot domains, with no reported browser errors. Rolling warm-up gaps and endpoint readouts were checked. This is verification of the visual trial, not the future frontend or live scenario API.

## Accepted service extension, still to implement

The current scenario response contains weights, metadata, mean and volatility, but no dated observations. Its means and volatility cannot reconstruct a historical curve. The existing schemas also prohibit undeclared fields.

Implementation requirements:

- Preserve `prices-v1`, its normal default and all independent oracle tests. Introduce a separate immutable, versioned demo fixture and select it explicitly at the composition root. Both scenario analysis and execution use the selected service fixture; keep final A100/B100/C10 prices consistent with the existing paper trades.
- Extract the existing fixed-weight return construction into a shared pure server helper. Derive summaries, hypothetical growth and rolling volatility from that same sequence. Add method/window metadata and optional dated history to the published scenario schema, then compute and persist it when creating the scenario.
- Return the persisted history through the existing scenario GET. This preserves the six operation URLs while deliberately extending the contract. Existing JSONB scenario results can hold the extra data; this does not inherently require a database migration.
- Keep the browser responsible for plotting/formatting. Do not duplicate weighting, compounding and rolling statistics in JavaScript under the label of presentation formatting.
- Preserve original scenario fixture/calculation versions. New READY results under either fixture include complete persisted history. Old READY scenarios may legitimately omit it: display Historical chart unavailable, retain the original tables and preserve existing commit eligibility. Never substitute the new demo path or live weights, backfill on GET or treat malformed history as valid omission.
- Test the favorable BUY 1 B example and unfavorable/trade-off cases. BUY 1 A increases exposure and should show higher volatility; SELL 1 A to cash should show flat indexed growth and zero volatility. Chart labels must follow the result rather than promise improvement.

An immutable fixture asset plus client calculations is technically possible without changing response fields, but it moves financial calculations into the browser and requires explicit parity/versioning rules. The server-history extension better preserves the agreed thin frontend and existing layer boundaries.

## Evidence retained for spec synthesis

The [evidence register](evidence/README.md) separates prototype checks from future application acceptance. It retains the reviewed raw fixture and the promoted `prices-demo-v2` fixture (identical prices, version label changed), a screenshot, the chart's precomputed data and an [independent numerical oracle](evidence/independent-history-oracle.md). The latter derives Current/BUY 1 B/BUY 1 A/SELL 1 A results without importing production risk code. BUY 1 A and SELL 1 A are numerical acceptance cases; they were not browser-tested variants of the prototype. No machine-readable interaction trace was retained, and the remote-runtime preview does not prove offline operation or real API integration.

## Course alignment

Ch. 2 §2.6-2.8: update OpenAPI first and extend conformance/browser assertions to the optional history. Ch. 3 §3.7: make the additional field explicit and preserve old-scenario behavior. Ch. 5 §5.5: keep the calculation in pure, independently testable server code and the browser as a presentation client. Ch. 7 and ADR-0006: histories remain tied to the reviewed scenario/version; fresh analysis and explicit approval are still required after a conflict. The numerical units and original mean/sample-volatility conventions remain those in `docs/risk-fixture-oracle.md` and `_internal/course/course-references.md`.

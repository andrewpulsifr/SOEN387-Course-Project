# Frontend history evidence register

Retained on 2026-11-15 so a fresh spec writer does not depend on this chat's private visualization directory. These are supporting inputs, excluded from the submission with `_internal/`. They do not implement or verify the future service/frontend.

| File | Role |
| --- | --- |
| [prices-illustrative-v2-preview.json](prices-illustrative-v2-preview.json) | Exact reviewed raw synthetic fixture, original version label and price bytes. |
| [prices-demo-v2.json](prices-demo-v2.json) | Authoritative proposed demo fixture: identical price arrays, only version promoted to `prices-demo-v2`. During implementation copy this into packaged service assets unchanged. |
| [independent-history-oracle.md](independent-history-oracle.md) | Independently derived expected values for Current, BUY 1 B, BUY 1 A and SELL 1 A. No production risk code produced these expectations. |
| [comparison-data.json](comparison-data.json) | Prototype's precomputed Current/BUY 1 B chart payloads and summary. Its floating-point values were checked against exact-rational expectations. |
| [comparison-tested.jpg](comparison-tested.jpg) | Observed prototype browser view. A visual reference, not the final application, final styling or a golden screenshot test. |

## Provenance and immutability

Raw fixture SHA-256: `911e5869502279b497a201f3cb6cabda704e06b0b49160bb22bf0bdb01ffc009`.

Promoted `prices-demo-v2.json` SHA-256: `e8a7f97ef39b71c33e99ce2e2507a89ca3de5afad4563badca0a890880b1eef6`.

The promoted fixture must compare equal to the raw JSON after removing the top-level `version` from both. Do not regenerate either fixture at startup, choose a path per proposal, or overwrite `clearfolio/fixtures/prices-v1.json`. The reviewed price content is authoritative; changing it requires a new version and independently reviewed expectations.

The source generator retained the first path from `random.Random(387)` using independent normal shocks. A used drift/dispersion (0.0008, 0.012) for 15 observations, (-0.0025, 0.026) for 20 and (0.0018, 0.016) for 25. B's daily change was `0.0005 - 0.35 * A_dispersion * A_shock + 0.006 * B_shock`. Each A/B path was normalized to final CAD100 and rounded to cents using half-up rounding; C stayed CAD10. This constructed example has calm, decline and recovery periods; it is not a calibrated market model, live data or a forecast. The immutable cent-exact file, not RNG behavior across environments, is the test input.

## Established prototype evidence

- Both chart JSON payloads passed the installed renderer's static payload/import/syntax/DOM-reference validation.
- Both plotted series and all four legend controls, keyboard toggling, both method descriptions, grouped date/value inspection and fixed domains were inspected in the browser.
- The browser log query returned no entries at the checked point.
- The independent review found maximum prototype index error about `4.2633e-14` and rolling-volatility error about `1.7348e-18` for Current/BUY 1 B.

## Evidence not established

- No machine-readable browser trace or repeatable live-frontend test suite was retained from this visual trial.
- BUY 1 A and SELL 1 A are independent numerical oracle cases, not browser-tested prototype variants.
- The prototype embedded precomputed data and imported a remote chart runtime. It did not create/read a real scenario, demonstrate offline operation, change the portfolio, or test the future application's controls/auth/replay/stale recovery.

The accepted implementation must supply the actual Chromium → HTTP → disposable PostgreSQL evidence specified in [the canonical findings](../frontend-design.md). Original-fixture regression values remain in [the existing independent oracle](../../../docs/risk-fixture-oracle.md).

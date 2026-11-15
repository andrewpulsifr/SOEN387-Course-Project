# ClearFolio brand guidelines

Chosen during the minimal-frontend grill on 2026-11-15, after the owner delegated the branding choice. This guide defines the visual direction for the frontend spec; it does not implement the application.

## Direction

Use the visual character of an investment committee's working papers: a warm page, dark ink, aligned figures and a deliberate place for the final decision. This connects the name ClearFolio to the service's actual work: a group reviews a proposed paper trade, compares preserved evidence and commits against a reviewed portfolio version.

The company wordmark is **ClearFolio**. Its product descriptor is **Shared Paper Portfolio**. A short supporting line, where useful, is **Paper trades. Shared decisions.** The application header uses the product descriptor; it does not need a marketing hero.

## Research and interpretation

These sources inform the principles, rather than supply assets or a palette to copy:

- [Pentagram's Coller Capital identity](https://www.pentagram.com/work/coller-capital) describes a systematic financial identity with approachable communication. Apply precision through alignment, explicit versions and readable figures.
- [Ragged Edge's Papier identity](https://raggededge.com/partnerships/papier) builds on paper and ink. For ClearFolio, the folio idea suggests page proportions, ruled rows and editorial typography. Its logo is not reused.
- [Linear's interface refresh](https://linear.app/now/behind-the-latest-design-refresh) describes quieter navigation, fewer icons and warmer neutrals. Give the selected proposal and comparison the strongest hierarchy.
- [Notion's brand-campaign explanation](https://www.notion.com/blog/the-thinking-behind-our-latest-brand-campaign) distinguishes expressive brand communication from restrained product color. Carry character through the masthead, type and layout while keeping the financial evidence legible.

The paper/ink/pine/copper combination below is this project's design choice. The sources do not establish that a particular color produces trust or investment performance, or that the identity is globally unique.

## Palette

| Token | Hex | Use |
| --- | --- | --- |
| Paper | `#F4F0E6` | Page canvas and quiet sections |
| Surface | `#FFFDFA` | Proposal sheet, tables and form surfaces |
| Ink | `#24271F` | Headings, body text, amounts and chart labels |
| Muted | `#62665B` | Supporting text and required input boundaries |
| Pine | `#304B3C` | Primary action, links and the Current history series |
| Copper | `#A74B30` | Small brand accents and the Proposed history series |
| Rule | `#C9C9B9` | Decorative separators and nonessential gridlines |

Pine actions use Surface text. Hover and pressed states may use Ink as the fill, preserving Surface text. Secondary actions use Ink text on Surface with a Muted outline. A visible Pine focus outline, offset by a Surface gap, distinguishes keyboard focus. Keep disabled controls visibly disabled and explain blockers in adjacent text.

Copper identifies the proposed view; it does not mean loss, danger or a recommendation to trade. Statuses always have words. Error text may use `#94382B` on Surface with an explicit error heading; success text may use Pine. Verify any additional color pair before use.

Locally calculated opaque sRGB contrast ratios:

| Pair | Ratio |
| --- | --- |
| Ink / Paper | 13.32:1 |
| Ink / Surface | 14.93:1 |
| Muted / Paper | 5.17:1 |
| Muted / Surface | 5.79:1 |
| Surface / Pine | 9.41:1 |
| Surface / Copper | 5.60:1 |

These pairs exceed WCAG AA's 4.5:1 normal-text threshold. Rule is only 1.47:1 against Paper and 1.65:1 against Surface, so it is decorative: it must not be the sole input boundary, focus indicator or essential chart mark. Pine and Copper have only 1.68:1 contrast with each other; direct labels, distinguishable line patterns and accessible numeric values identify the series. Color calculations are not a full accessibility audit.

Sources: [W3C text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html), [use of color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html), [relative luminance](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance).

## Typography and mark

- Wordmark and main proposal heading: `Georgia, "Times New Roman", serif`, regular weight. Wordmark approximately 32px in the application masthead; proposal heading 28-32px. Keep the wordmark readable as ordinary text.
- Controls and body: `system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`, 16px body with about 1.5 line-height. Labels may be 14px; keep primary content at least 16px.
- CAD, quantities, versions, IDs and risk values: use tabular numerals. A system monospace stack may distinguish raw audit values and request details.
- Optional small mark: an original pair of offset folio leaves with two aligned ledger lines and a Copper fold. Use a simple inline SVG, with no letter badge, market arrow or stock illustration. The wordmark remains sufficient without the mark.
- Use local/system fonts and locally bundled assets. No font service, CDN or external image request is needed at demo time.

## Layout and interaction character

Build one selected proposal as a working sheet. The hierarchy is: saved trade terms, scenario comparison, next-step summary, explicit commit and receipt. A compact masthead contains the brand and demo context. Portfolio figures remain easy to find beside the proposal workflow.

Use generous space between sections and close alignment within tables. Prefer a few ruled sections over a grid of floating cards. Surfaces are flat; corners may be 4px. Avoid decorative gradients, translucent panels, oversized welcome copy, a separate card for every number and ornamental animation.

Use exact domain labels from `GLOSSARY.md`. Buttons say what happens: **Create proposal**, **Analyze proposal**, **Analyze again**, **Commit proposal**, **Retry/replay last commit**. Feedback names the observed result: **Proposal saved**, **Scenario ready**, **Portfolio changed**, **Commit outcome unknown**, **Trade committed**. Show backend error codes and request IDs in the details disclosure, with a readable explanation nearby.

## Two aligned historical views

The accepted comparison replaces the original horizontal bar with **Hypothetical growth of 100** and **Rolling 20-observation daily volatility**, using the selected READY scenario's persisted server-calculated history. The old repeating daily-return preview is also superseded. Full model, fixture and response decisions are in `frontend-design.md`.

- Current is a solid Pine line; Proposed is a dashed Copper line in both views. Use explicit category labels and numeric values, with Ink/Muted text. Meaning must not depend on distinguishing the colors or hovering.
- Both plots have the same ordered dates and selected scenario provenance. Keep each view's domain stable across series inspection; do not place growth and volatility on a dual axis.
- Growth starts at index 100. Use a readable index scale containing both complete series; it does not need a zero-origin Y axis. This is a hypothetical fixed-weight, daily-rebalanced historical allocation, not CAD or recorded ledger performance.
- Rolling volatility starts at zero and uses historical daily-decimal units. Keep it distinct from the full-window mean/volatility in the summary table. Do not annualize or convert displayed risk statistics to percentages.
- Connect observed points with straight segments. Do not smooth a curve into unsupported intermediate extrema. Keep true values for geometry; round only displayed labels. Index labels may use two places and daily-volatility labels enough precision to distinguish the results, with raw values available in details.
- The first 19 return observations have no rolling estimate, plus no estimate at the initial index point. Show a gap, not a zero line. A genuinely all-cash allocation has index 100 throughout and rolling volatility zero once its window exists.
- Provide titles/descriptions and keyboard-readable date/value access with an accessible HTML equivalent. If series toggles, a date inspector or method disclosures are introduced, each is a real control covered by browser tests. The prototype's runtime is not a production dependency requirement.
- Historical scenarios retain their own values/versions. Selection updates tables and both views together; invalid/non-READY selections must not inherit an old plot. A valid legacy READY result without history shows Historical chart unavailable and keeps its original tables/commit eligibility.
- Labels explain observed trade-offs. Copper does not mean an improved result; the proposed line may have lower growth or higher volatility.

Sources: [ONS chart labels](https://service-manual.ons.gov.uk/data-visualisation/build-specifications/chart-elements), [ONS axes and gridlines](https://service-manual.ons.gov.uk/data-visualisation/guidance/axes-and-gridlines), [W3C complex-image alternatives](https://www.w3.org/WAI/tutorials/images/complex/).

## Verification and course alignment

The implementer must inspect the rendered masthead, form states, tables, both history views and receipt in Chromium. Include favorable/increased-risk/all-cash comparisons, warm-up gaps, missing legacy history, long errors, stale-scenario labels, keyboard focus and a narrower stacked layout. This adds to the required real-control/API/database behavior checks; prototype screenshots and a static brand study are not application acceptance.

Chapters 2-3: presentation consumes the authoritative response shapes and error catalog; it adapts those responses into readable tables/chart without changing their meaning. Chapter 5: display formatting remains presentation logic, while trade/risk rules and authorization stay in the existing layers. Chapter 7: the reviewed scenario/version stays explicit through approval and stale recovery. Chapter 8: demo persona labels do not grant permission; the backend authorizes every request. Locators and adaptations are registered in `_internal/course/course-references.md` and ADR-0003 through ADR-0006.

The companion `_internal/frontend/brand-study.html` is an archived typography/palette specimen using the original Group 1 oracle and superseded bar layout. It has no live API connection or working controls; it is not the accepted history layout or numerical basis of the richer demo.

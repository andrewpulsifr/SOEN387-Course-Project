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
| Pine | `#304B3C` | Primary action, links and the Current volatility bar |
| Copper | `#A74B30` | Small brand accents and the Proposed volatility bar |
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

These pairs exceed WCAG AA's 4.5:1 normal-text threshold. Rule is only 1.47:1 against Paper and 1.65:1 against Surface, so it is decorative: it must not be the sole input boundary, focus indicator or essential chart mark. Pine and Copper have only 1.68:1 contrast with each other; labels and spatial separation identify chart categories. Color calculations are not a full accessibility audit.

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

## One chart

The accepted chart is a horizontal comparison of **Current** and **Proposed** daily volatility, using the selected READY scenario's returned values.

- Current is Pine; Proposed is Copper. Separate rows have persistent category names and visible numeric values. Labels use Ink, not the bar color.
- Use one shared linear axis starting at zero. Its upper bound contains both values. Preserve the true relative lengths, including a zero-length bar for zero volatility.
- Label the metric **Daily volatility** and the unit **Historical daily decimal**. Keep the table and chart in daily decimals, consistent with the contract; do not annualize, convert the displayed risk figures to percentages or invent a time series.
- The exact values remain available in the table/audit details. The chart can round displayed labels to eight decimal places, without rounding the underlying bar proportions.
- Associate the SVG with a title and description; the adjacent HTML table supplies the same information. The values are readable without hovering or distinguishing colors.
- Historical scenarios retain their own values and versions. Selecting another scenario updates both table and chart. Non-READY states do not display an old chart as the newly selected result.

Sources: [ONS chart labels](https://service-manual.ons.gov.uk/data-visualisation/build-specifications/chart-elements), [ONS axes and gridlines](https://service-manual.ons.gov.uk/data-visualisation/guidance/axes-and-gridlines), [W3C complex-image alternatives](https://www.w3.org/WAI/tutorials/images/complex/).

## Verification and course alignment

The implementer must inspect the rendered masthead, form states, table, chart and receipt in Chromium. Include zero and nonzero chart values, long errors, stale-scenario labels, keyboard focus and a narrower stacked layout. This visual check adds to the required real-control/API/database behavior checks; a static brand study is not frontend verification.

Chapters 2-3: presentation consumes the authoritative response shapes and error catalog; it adapts those responses into readable tables/chart without changing their meaning. Chapter 5: display formatting remains presentation logic, while trade/risk rules and authorization stay in the existing layers. Chapter 7: the reviewed scenario/version stays explicit through approval and stale recovery. Chapter 8: demo persona labels do not grant permission; the backend authorizes every request. Locators and adaptations are registered in `_internal/course/course-references.md` and ADR-0003 through ADR-0006.

The companion `_internal/frontend/brand-study.html` is a static visual specimen using the independent Group 1 BUY 1 B oracle. It has no live API connection or working application controls.

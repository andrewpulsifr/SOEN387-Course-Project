# Readability design notes

**Goal:** make the existing technical evidence easier to use for learning and presenting. Preserve the request order, transaction behavior, drill warnings, and implementation sources.

## What made the original harder to use

| Original friction | Change | Expected practical benefit |
| --- | --- | --- |
| Dense explanation mixed with many file and line references | Short explanation followed by a named source link; optional internals | Keep the idea and its evidence together without interrupting every sentence |
| Architecture map before the concrete request | Request and before/after state first; layer map later | Give abstract responsibilities a concrete anchor |
| Flat list of 30 questions with pointers only | Six sets of five questions with revealable answers and sources | Practice recall and check the explanation immediately |
| Long live demo mixed with preparation and fallback | Separate pre-flight, timed cue sheet, recovery, and questions | Find the next action while presenting |
| Five-minute talk plus about nine minutes of actions | Five-minute talk, seven-minute demo target, three-minute questions | Budget the full fifteen-minute slot; validate by rehearsal |
| IDs, roles, and bodies carried across distant steps | State strip and values repeated at point of use | Reduce searching backward after interruption |
| Reset commands detached from fallback preconditions | Explain volume deletion at each reset and require a clean fallback seed | Avoid confusing replay with rerunning a mutating flow |

## Evidence used

W3C COGA recommends short purpose-first chunks, keeping needed values at each step, and showing completed/current/next steps so a person can resume after distraction. These directly inform the checkpoints and demo cue sheet. COGA is supplemental guidance rather than an additional WCAG conformance requirement. [Succinct text](https://www.w3.org/WAI/WCAG2/supplemental/patterns/o3p05-succinct-text/), [memory demands](https://www.w3.org/WAI/WCAG2/supplemental/patterns/o6p05-low-cognition/), [clear steps](https://www.w3.org/WAI/WCAG2/supplemental/patterns/o1p04-clear-steps/).

General learning research supports worked examples and retrieval practice in the studied tasks. Using a real request followed by explain-or-predict checks is an instructional design inference for this codebase; the cited studies do not establish an ADHD-specific code-comprehension effect. [Sweller and Cooper 1985](https://onderwijs.felienne.nl/vakdidactiek/materiaal/sweller_worked_examples.pdf), [Roediger and Karpicke 2006](https://learninglab.psych.purdue.edu/downloads/2006/2006_Roediger_Karpicke_PsychSci.pdf).

Browser color labels, contrast, keyboard focus, and reflow draw on [WCAG 2.2](https://www.w3.org/TR/WCAG22/). Checking selected criteria does not establish full WCAG conformance.

The toolkit's [research notes](../../../learning-docs-toolkit/evidence.md) contain seventeen evidence entries and their limits, including Barkley's executive-function model, Sonuga-Barke's delay-aversion model, adult ADHD planning research, and Mayer's multimedia-learning work. Those models do not validate a particular font, a fixed chunk length, nine semantic colors, or progress rewards. This edition uses a restrained labelled palette and adjustable time estimates as design defaults.

## Colour and contrast revision

The original body text already had approximately 15.7:1 contrast against white, but the section borders were only about 1.4:1. Similar pale backgrounds made section boundaries, code, and optional details difficult to distinguish. The owner selected dark major-section bands on 15 November 2026.

Both exporters now read one palette and callout-label mapping from the separate toolkit's `assets/theme.json`. Navy bands identify major sections; lighter neutral bands identify checkpoints, drills, and question groups. Strong neutral boundaries use `#687B87`, about 4.4:1 against white. Optional detail remains neutral. Table headers and alternating neutral rows support horizontal tracking; code has a visible boundary. This is a design choice to test with the reader, not a measured learning outcome.

| Meaning | Visible label | Text and background | Approximate text contrast |
| --- | --- | --- | --- |
| Major section | Section number and heading | White on `#203E50` | 11.3:1 |
| Main explanation | Key idea | `#245C74` on `#EAF3FB` | 6.6:1 |
| Prediction or expected result | Check or Expect | `#225E4A` on `#EAF4EE` | 6.8:1 |
| Something to account for before acting | Warning or Consequence | `#815518` on `#FFF3D6` | 5.9:1 |

Green identifies an expected result, including an expected 401 or 403; it does not imply successful authorization. Explicit labelled Markdown blockquotes carry this intent into both formats. Ordinary quotations retain ordinary styling. The former automatic styling of each section's first paragraph has been removed.

The strongest direct support is W3C COGA's recommendation to distinguish logical regions using headings, borders, spacing, and shading, while avoiding clutter. [Page structure](https://www.w3.org/WAI/WCAG2/supplemental/patterns/o2p03-page-structure/), [whitespace](https://www.w3.org/WAI/WCAG2/supplemental/patterns/o3p10-whitespace/).

An adult ADHD visual-search experiment found longer disengagement from an irrelevant colour distractor after initial capture; group differences were small and the task was not documentation reading. A three-child classroom study reported benefits during relevant-word highlighting, but baseline and intervention tasks also differed. Reserving strong emphasis for useful information is a design inference from these studies. Neither establishes an optimal hue or universal ADHD palette. [Zhang et al. 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC12330872/), [Santos and Albuquerque 2021](https://www.scielo.br/j/ptp/a/mhWvnW74KSMFvkWJTGycRny/?lang=en). Toolkit entries E13–E17 record the populations, tasks, limits, and applications.

Browser navigation adds a written **Current** label and underline. A two-tone focus ring uses white beside dark surfaces and amber beside light surfaces. Forced-colour rules use system colours and preserve borders and labels; print rules retain heading levels and rules when fills are removed. These address selected accessibility concerns. WCAG requires 4.5:1 for ordinary text and 3:1 for required control/state cues; 3:1 for every decorative section border is a voluntary target rather than a WCAG requirement. [Text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html).

### Validation limits

The toolkit's four focused tests pass for colour pairs, explicit callouts, ordinary quotations, shared heading styles, and content preservation. DOM-model checks pass for section navigation, place markers, copying, source panels, local links, and offline assets. Both Word editions are rendered and all 29 final pages are reviewed: 17 walkthrough pages and 12 demo pages. Exact command blocks and all thirty questions are checked for preservation. Word keeps an action or command with its immediately following expected result, and keeps a reset consequence with its command.

The app's browser URL policy blocks the local HTML tab. Live desktop/narrow layout, 200 percent zoom, text-spacing, grayscale, forced-colour, and print inspection therefore remain unverified in a real browser. The relevant CSS rules and no-JavaScript document structure are reviewed, but these are not substitutes for those visual checks or a claim of WCAG conformance.

### Reader feedback to collect

No personal usability result has been measured. When using the revised guides, record these observations:

| Task | What to record | Status |
| --- | --- | --- |
| Find Checkpoint 4 in the walkthrough | Where the search starts, hesitation, backward searches | Awaiting reader feedback |
| Locate the expected response for demo step 7 | Whether both the member rejection and approver result are found | Awaiting reader feedback |
| Resume demo step 10 after an interruption | Whether role, key, body, and next action are found without searching backward | Awaiting reader feedback |

## Check whether it helps

Try these tasks when using the documents:

1. Find the commit entry point without reading the whole page.
2. Explain the lock, version, and key with a different failure example for each.
3. After an interruption, identify the current demo role, values, and next action.
4. Predict a rejection before revealing the answer.
5. Choose the files for one response-field change.

Notice where you hesitate or search backward. Adjust the chunking or detail visibility from that experience. This usability check does not measure ADHD symptoms or prove a learning benefit.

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

The toolkit's `evidence.md` contains twelve sources and their limits, including Barkley's executive-function model, Sonuga-Barke's delay-aversion model, adult ADHD planning research, and Mayer's multimedia-learning work. Those models do not validate a particular font, a fixed chunk length, nine semantic colors, or progress rewards. This edition uses a restrained labelled palette and adjustable time estimates as design defaults.

## Check whether it helps

Try these tasks when using the documents:

1. Find the commit entry point without reading the whole page.
2. Explain the lock, version, and key with a different failure example for each.
3. After an interruption, identify the current demo role, values, and next action.
4. Predict a rejection before revealing the answer.
5. Choose the files for one response-field change.

Notice where you hesitate or search backward. Adjust the chunking or detail visibility from that experience. This usability check does not measure ADHD symptoms or prove a learning benefit.

# ClearFolio learning editions

Start with the walkthrough to learn the current code. Use the final-demo guide to rehearse the packaged workspace and the individual defense.

| Purpose | Browser | Markdown | Word |
| --- | --- | --- | --- |
| Follow one proposal and practice changes | [Walkthrough](code-walkthrough.html) | [Source](code-walkthrough.md) | [Word](code-walkthrough.docx) |
| Rehearse and present the final demo | [Final demo](final-demo.html) | [Source](final-demo.md) | [Word](final-demo.docx) |
| Show product, architecture and recovery | [Three offline slides](../final/demo/slides.html) | | |

The browser editions work directly from disk. Use the section picker or the full page, open the numbered source panels where offered, and reveal the answers after making a prediction. JavaScript references name the function and line in the checkout. The Word editions expand the answers. Word code links open the pinned source when online.

## Code baseline and archives

The current walkthrough covers `c4d4574`. The successful packaged rehearsal used `79399d4`. Both revisions export identical service files. The [c4f333e milestone archive](archive/c4f333e/README.html) preserves its saved source panels and Word editions. The [first milestone archive](archive/40bad73/README.md) records the `40bad73` edition.

Markdown is the editable source. Build the browser editions from the reviewed code checkout so the embedded snapshots match the stated revision. Confirm the revision in each edition after a refresh.

## Rebuild the editions

The sibling `learning-docs-toolkit` repository contains the HTML renderer and Word exporter. Run these commands from the project root with Node.js 18 or later and a Python 3.10+ interpreter that has `python-docx` installed.

```sh
node ../learning-docs-toolkit/build.mjs --root . --check _internal/learning/README.md _internal/learning/code-walkthrough.md _internal/learning/final-demo.md
node ../learning-docs-toolkit/build.mjs --root . --project ClearFolio --tokens-dir /tmp/clearfolio-learning-tokens _internal/learning/README.md _internal/learning/code-walkthrough.md _internal/learning/final-demo.md
```

```sh
REVISION=c4d4574
CODE_BASE="https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/$REVISION"
python3 ../learning-docs-toolkit/export_docx.py \
  --tokens /tmp/clearfolio-learning-tokens/code-walkthrough.json \
  --source _internal/learning/code-walkthrough.md --root . \
  --project ClearFolio --code-base "$CODE_BASE" \
  --output _internal/learning/code-walkthrough.docx
python3 ../learning-docs-toolkit/export_docx.py \
  --tokens /tmp/clearfolio-learning-tokens/final-demo.json \
  --source _internal/learning/final-demo.md --root . \
  --project ClearFolio --code-base "$CODE_BASE" \
  --output _internal/learning/final-demo.docx
python3 _internal/learning/keep_demo_cues.py _internal/learning/final-demo.docx
```

Review the links, code snapshots and Word pagination before presenting. The [readability design notes](design-notes.md) explain the navigation and emphasis choices.

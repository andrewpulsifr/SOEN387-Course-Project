# ClearFolio learning documents

**Start with the browser walkthrough to learn the code. Use the demo guide when rehearsing or presenting.** Each has an editable Markdown source and an offline Word edition in this folder.

| Purpose | Browser | Markdown source | Word |
| --- | --- | --- | --- |
| Learn the request flow and practice changes | [Walkthrough](code-walkthrough.html) | [Walkthrough source](code-walkthrough.md) | [Walkthrough Word](code-walkthrough.docx) |
| Rehearse and run the milestone demo | [Demo guide](milestone-demo.html) | [Demo source](milestone-demo.md) | [Demo Word](milestone-demo.docx) |

Open the `.html` files directly in a browser; they do not need a server or Wi-Fi. Code links open a numbered source panel. Use the section picker to focus on one unit, or restore the whole document. Optional detail stays available under descriptive headings. Place markers can be saved by the browser; they do not measure mastery.

Word expands the optional details and answer keys. Its headings work with Word's Navigation Pane. All editions contain the same source text; only the reading controls differ.

The navy bands mark major sections; lighter bands mark checkpoints, drills, and question groups. Blue **Key idea** callouts identify the main explanation, green **Check** or **Expect** callouts identify practice and expected results, and amber **Warning** or **Consequence** callouts identify something to account for before acting. Green means an expected result, including an expected rejection; it does not mean every response is a success. These meanings are always written in text.

## Keep versions aligned

The source code baseline is `c4f333e`. The first editions, built against `40bad73`, are kept unchanged in [`archive/40bad73/`](archive/40bad73/README.md). The Markdown is the editable source; browser and Word files are derived editions. Code shown inside a browser source panel is a snapshot taken at build time. Rebuild after changing code or documentation.

The separate local Git repository `learning-docs-toolkit` contains the evidence, rules, templates, renderer, and Word exporter. Keep it beside this project on the Desktop, or substitute its location below. It has no remote configured.

From the project root, with the toolkit beside it:

```sh
node ../learning-docs-toolkit/build.mjs --root . --project ClearFolio --tokens-dir /tmp/clearfolio-learning-tokens _internal/learning/README.md _internal/learning/code-walkthrough.md _internal/learning/milestone-demo.md
python3 ../learning-docs-toolkit/export_docx.py --tokens /tmp/clearfolio-learning-tokens/code-walkthrough.json --source _internal/learning/code-walkthrough.md --root . --project ClearFolio --code-base https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e --output _internal/learning/code-walkthrough.docx
python3 ../learning-docs-toolkit/export_docx.py --tokens /tmp/clearfolio-learning-tokens/milestone-demo.json --source _internal/learning/milestone-demo.md --root . --project ClearFolio --code-base https://github.com/andrewpulsifr/SOEN387-Course-Project/blob/c4f333e --output _internal/learning/milestone-demo.docx
```

Browser builds require Node.js 18 or later. Word exports require Python 3.10 or later with `python-docx`; these are documentation tools, not service dependencies. Update the code revision when rebuilding against a later implementation. Inspect Word pagination after an export.

## Why the layout changed

See [design notes](design-notes.md) for the readability audit, evidence, and limits. The changes aim to reduce backtracking and help you resume after interruption. Their usefulness still needs your feedback from reading the code and rehearsing the demo.

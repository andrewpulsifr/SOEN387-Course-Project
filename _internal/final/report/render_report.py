"""Render the intentionally small Markdown subset used by final-report.md.

Usage: python3 render_report.py /absolute/output.pdf
Requires reportlab==5.1.2; rendering dependencies do not belong to the service.
Explicit page breaks keep the seven-page editorial structure reviewable.
"""

import argparse
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
)


INK = colors.HexColor("#183447")
TEAL = colors.HexColor("#13766D")
STYLES = {
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=10.2,
                           leading=13.1, spaceAfter=8, textColor=INK,
                           alignment=TA_LEFT),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=27,
                         leading=31, spaceAfter=8, textColor=TEAL),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=15,
                         leading=19, spaceBefore=5, spaceAfter=9, textColor=TEAL,
                         keepWithNext=True),
    "h3": ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=11.3,
                         leading=14, spaceBefore=4, spaceAfter=8, textColor=TEAL,
                         keepWithNext=True),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=8.1,
                           leading=10.7, spaceAfter=10, textColor=INK),
}


def flowables(source):
    blocks = source.strip().split("\n\n")
    story = []
    for block in blocks:
        if block == "<!-- pagebreak -->":
            story.append(PageBreak())
        elif block.startswith("```text\n") and block.endswith("\n```"):
            story.append(Preformatted(block[8:-4], STYLES["code"]))
        elif block.startswith("#"):
            prefix, text = block.split(" ", 1)
            story.append(Paragraph(escape(text), STYLES["h" + str(len(prefix))]))
        else:
            story.append(Paragraph(escape(block.replace("\n", " ")), STYLES["body"]))
    return story


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(TEAL)
    canvas.line(48, 43, 564, 43)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(INK)
    canvas.drawString(48, 29, "ClearFolio | SOEN 387 | Andrew Pulsifer | November 2026")
    canvas.drawRightString(564, 29, f"{doc.page} / 7")
    canvas.restoreState()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).with_name("final-report.md").read_text()
    document = SimpleDocTemplate(
        str(args.output), pagesize=letter, rightMargin=48, leftMargin=48,
        topMargin=43, bottomMargin=55, title="ClearFolio - Final project report",
        author="Andrew Pulsifer", subject="SOEN 387 Shared Paper Portfolio",
        pageCompression=1,
    )
    document.build(flowables(source), onFirstPage=footer, onLaterPages=footer)
    print(args.output)


if __name__ == "__main__":
    main()

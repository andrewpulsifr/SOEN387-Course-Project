"""Check the final report's deliverable structure, independent of the renderer.

Run from the repository root with the separately delivered PDF as the argument.
Content accuracy and visual readability still require the recorded human review.
"""

import argparse
from pathlib import Path

from pypdf import PdfReader


SECTIONS = (
    "1. Overview", "2. Contract and interface", "3. Architecture",
    "4. Data model and concurrency", "5. Foreign integration and failure handling",
    "6. Security self-review", "7. AI collaboration log",
    "8. Limitations and future work", "9. Run and verification instructions",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()
    source = Path(__file__).with_name("final-report.md").read_text()
    for section in SECTIONS:
        assert "## " + section in source, f"Missing source section: {section}"
    assert "_internal/" not in source, "Submitted prose links to excluded material"
    reader = PdfReader(args.pdf)
    assert 5 <= len(reader.pages) <= 7, f"Page count: {len(reader.pages)}"
    pages = [page.extract_text() for page in reader.pages]
    for index, page in enumerate(pages, 1):
        assert len(page.split()) >= 150, f"Unexpectedly empty page {index}"
        assert f"{index} / {len(pages)}" in page, f"Missing page footer {index}"
        assert "\ufffd" not in page and "\u25a0" not in page, f"Bad glyph on page {index}"
    text = "\n".join(pages)
    for section in SECTIONS:
        assert section in text, f"Missing rendered section: {section}"
    print(f"PASS: nine sections, {len(pages)} populated numbered pages, no replacement glyphs")


if __name__ == "__main__":
    main()

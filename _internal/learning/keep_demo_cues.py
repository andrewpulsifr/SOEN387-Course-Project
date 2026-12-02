"""Keep actions, commands and expected results together in the Word cue sheet."""

import argparse
from pathlib import Path

from docx import Document


def keep_cues(path):
    document = Document(path)
    action = []
    for paragraph in document.paragraphs:
        if paragraph.text.startswith("Do:"):
            action = [paragraph]
        elif paragraph.text.startswith("Expect:") and action:
            for line in action:
                line.paragraph_format.keep_with_next = True
                line.paragraph_format.keep_together = True
            action = []
        elif action:
            action.append(paragraph)
    document.save(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", type=Path)
    keep_cues(parser.parse_args().edition)

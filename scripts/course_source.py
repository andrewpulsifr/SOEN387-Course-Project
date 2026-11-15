"""Resolve a course-source alias for a ticket run (docs/agents/class-alignment.md).

    python3 scripts/course_source.py "<Ref>/chapter5/app.py"        # prints the real path
    python3 scripts/course_source.py "<Notes>/file.pdf" 4 5         # prints the text of pages 4 and 5

Aliases are expanded by expand_source_alias in scripts/alignment-checks.sh, the single alias table.
Exits 1 with a reason on stderr if the source cannot be opened; the caller notes it and continues.
"""
import subprocess
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent / "alignment-checks.sh"


def expand(alias):
    out = subprocess.run(["bash", "-c", '. "$0"; expand_source_alias "$1"', str(LIB), alias],
                         capture_output=True, text=True)
    return out.stdout.strip()


def main(argv):
    if not argv:
        sys.exit(__doc__)
    path = expand(argv[0])
    if not path or not Path(path).is_file():
        sys.exit(f"not opened (cannot resolve or find {argv[0]})")
    if len(argv) == 1:
        print(path)
        return
    import pypdf
    reader = pypdf.PdfReader(path)
    for page in argv[1:]:
        n = int(page)
        if not 1 <= n <= len(reader.pages):
            sys.exit(f"not opened (page {n} outside 1-{len(reader.pages)} in {argv[0]})")
        print(f"--- page {n} ---")
        print(reader.pages[n - 1].extract_text())


if __name__ == "__main__":
    main(sys.argv[1:])

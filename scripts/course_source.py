"""Resolve and search course sources for a ticket run (docs/agents/class-alignment.md).

    python3 scripts/course_source.py "<Ref>/chapter5/app.py"        # prints the real path
    python3 scripts/course_source.py "<Notes>/file.pdf" 4 5         # prints the text of pages 4 and 5
    python3 scripts/course_source.py "<A2>/postgres_booking.py"     # prints the file at the A2 pin, numbered
    python3 scripts/course_source.py "<A2>@REV/path"                # same, at git revision REV
    python3 scripts/course_source.py toc "<Notes>/file.pdf"         # bookmarks, else headings per page (<= 80 lines)
    python3 scripts/course_source.py find "regex" [--src "<alias prefix>"]... [--all]
    python3 scripts/course_source.py verify                         # the register check: missing:/changed: lines
    python3 scripts/course_source.py hash "<alias>"                 # prints a register line: <sha256>  <alias>

find is case-insensitive and prints at most 40 hits plus a total. By default it searches the registered
sources; --src searches an alias prefix (a folder, a file or a name prefix); --all searches the corpus
(notes, book, slide PDFs, tutorials, code). A PDF page is one hit; a text file gives one hit per line.
Slide hits are tagged [aid]: slides are summaries, so open the original before you cite one.

Aliases are expanded by expand_source_alias in scripts/alignment-checks.sh, the single alias table.
<A2> is read from git at the pin (A2_PIN in that file), never from the working tree.
Exits 1 with a reason on stderr if the source cannot be opened; the caller notes it and continues.
"""
import functools
import hashlib
import logging
import os
import re
import subprocess
import sys
from pathlib import Path

logging.getLogger("pypdf").setLevel(logging.ERROR)  # damaged PDFs warn once per object

LIB = Path(__file__).resolve().parent / "alignment-checks.sh"

TOC_LIMIT = 80
FIND_LIMIT = 40
SNIPPET = 160
SKIP_DIRS = {".venv", "site-packages", "__pycache__", "90-review-needed", "versions", ".git"}
TEXT_EXT = {".py", ".md", ".txt", ".yaml", ".yml", ".sql", ".json", ".proto", ".sh", ".toml", ".cfg", ".ini", ".html"}
CORPUS = ["<Notes>/", "<KB>/20-lecture-slides/", "<KB>/30-tutorials/", "<KB>/40-code-examples/"]
SLIDES = "<KB>/20-lecture-slides/"
A2_FORM = re.compile(r"^<A2>(?:@([^/]+))?/(.*)$", re.S)
NOT_OPENED_A2 = "not opened (A2 path is git-ignored or unversioned)"


def bash(snippet, *args):
    out = subprocess.run(["bash", "-c", f'. "$0"; {snippet}', str(LIB), *args], capture_output=True, text=True)
    return out.stdout.strip()


def expand(alias):
    return bash('expand_source_alias "$1"', alias)


@functools.lru_cache(maxsize=None)
def a2_pin():
    return bash('echo "$A2_PIN"')


@functools.lru_cache(maxsize=None)
def a2_root():
    return bash("a2_root")


def a2_split(alias):
    """(rev, path) for "<A2>/path" or "<A2>@REV/path"; None for any other alias."""
    m = A2_FORM.match(alias)
    return (m.group(1) or a2_pin(), m.group(2)) if m else None


def a2_git(*args):
    root = a2_root()
    if not root:
        sys.exit("not opened (cannot resolve A2)")
    return subprocess.run(["git", "-C", root, *args], capture_output=True)


def a2_blob(alias):
    """The bytes of an <A2> alias at its revision; exits 1 with a not-opened reason on failure."""
    rev, path = a2_split(alias)
    if a2_git("rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}").returncode != 0:
        sys.exit(f"not opened (A2 revision {rev} not found)")
    shown = a2_git("show", f"{rev}:{path}")
    if shown.returncode != 0:
        sys.exit(NOT_OPENED_A2)
    return shown.stdout


def source_bytes(alias):
    """The bytes a register line hashes: the pinned blob for <A2>, else the file."""
    if a2_split(alias):
        return a2_blob(alias)
    path = expand(alias)
    if not path or not Path(path).is_file():
        sys.exit(f"not opened (cannot resolve or find {alias})")
    return Path(path).read_bytes()


def numbered(data):
    text = data.decode("utf-8", errors="replace")
    return "\n".join(f"{i:6}\t{line}" for i, line in enumerate(text.splitlines(), 1))


# ---- toc -------------------------------------------------------------------------------------

HEADING = re.compile(r"^(?P<num>\d+\.\d+(?:\.\d+)*)\s+[A-Z]")
LISTING = re.compile(r"^(?P<num>Listing \d+\.\d+)\s*[:(]")
CHAPTER = re.compile(r"^Chapter \d+$")
LEADERS = re.compile(r"(\.\s){3,}")


def bookmarks(reader):
    out = []

    def walk(items, depth):
        for item in items:
            if isinstance(item, list):
                walk(item, depth + 1)
                continue
            try:
                out.append((depth, reader.get_destination_page_number(item) + 1, str(item.title)))
            except Exception:
                out.append((depth, None, str(getattr(item, "title", ""))))

    try:
        walk(reader.outline, 0)
    except Exception:
        return []
    return out


def usable(marks):
    """Bookmarks help only when they resolve, and to mostly distinct pages."""
    pages = {p for _, p, _ in marks}
    return bool(marks) and None not in pages and len(pages) >= 2 and 2 * len(pages) >= len(marks)


def scan_headings(reader):
    """(tier, page, text): chapter lines first, then N.N headings, listing captions, then N.N.N."""
    found, seen = [], set()
    for n, page in enumerate(reader.pages, 1):
        lines = [ln.strip() for ln in (page.extract_text() or "").splitlines()]
        if sum(1 for ln in lines if LEADERS.search(ln)) >= 3:
            continue  # a printed table of contents: its page numbers are not PDF pages
        for line in lines:
            if "(continued)" in line:
                continue
            if CHAPTER.match(line):
                found.append((0, n, line))
                continue
            m = HEADING.match(line)
            if m and m.group("num") not in seen:
                seen.add(m.group("num"))
                found.append((1 if m.group("num").count(".") == 1 else 3, n, line))
            elif not m and LISTING.match(line):
                found.append((2, n, line))
    return found


def toc(argv):
    if len(argv) != 1:
        sys.exit('usage: course_source.py toc "<alias.pdf>"')
    path = expand(argv[0])
    if not path or not Path(path).is_file():
        sys.exit(f"not opened (cannot resolve or find {argv[0]})")
    import pypdf
    reader = pypdf.PdfReader(path)
    marks = bookmarks(reader)
    if usable(marks):
        out = [f"p{p}\t{'  ' * d}{t.strip()}" for d, p, t in marks]
        if len(out) > TOC_LIMIT:
            out = out[:TOC_LIMIT - 1] + [f"... {len(out) - TOC_LIMIT + 1} more bookmarks not shown"]
    else:
        found = scan_headings(reader)
        order = sorted(range(len(found)), key=lambda i: found[i][0])  # stable: page order inside a tier
        kept = set(order if len(found) <= TOC_LIMIT else order[:TOC_LIMIT - 1])
        keep = [f for i, f in enumerate(found) if i in kept]
        out = [f"p{p}\t{t[:100]}" for _, p, t in keep]
        if len(keep) < len(found):
            out.append(f"... {len(found) - len(keep)} more headings not shown (chapters, then N.N, then listings first)")
    print("\n".join(out))


# ---- find ------------------------------------------------------------------------------------


@functools.lru_cache(maxsize=None)
def alias_roots():
    """(real path prefix, alias prefix) pairs derived from the single alias table, longest first."""
    pairs = []
    for name in ("Notes", "Ref", "KB", "Milestone", "Ch8", "Drive"):
        probe = expand(f"<{name}>/x")
        if probe.endswith("/x"):
            pairs.append((probe[:-1], f"<{name}>/"))
    return sorted(pairs, key=lambda pair: -len(pair[0]))


def to_alias(real):
    for prefix, alias in alias_roots():
        if real.startswith(prefix):
            return alias + real[len(prefix):]
    return real


def register_sources():
    register = bash('echo "$ALIGN_REGISTER"')
    try:
        lines = Path(register).read_text().splitlines()
    except OSError:
        return []
    return [ln.split("  ", 1)[1].strip() for ln in lines if ln.strip() and not ln.startswith("#") and "  " in ln]


def walk(root, prefix=None):
    """Searchable files under root (skipping vendored and review folders), optionally filtered by name prefix."""
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            full = os.path.join(base, name)
            if prefix is None or full.startswith(prefix):
                yield full


def src_files(prefix):
    """Aliases and real paths for a --src prefix. An A2 prefix lists the pinned tree, not the working tree."""
    if prefix.startswith("<") and prefix.endswith(">") and "/" not in prefix:
        prefix += "/"
    split = a2_split(prefix)
    if split:
        rev, path = split
        listing = a2_git("ls-tree", "-r", "--name-only", rev).stdout.decode("utf-8", "replace").splitlines()
        head = f"<A2>@{rev}/" if prefix.startswith("<A2>@") else "<A2>/"
        return [(head + f, None) for f in listing if f.startswith(path)]
    real = expand(prefix)
    if not real:
        return []
    if os.path.isfile(real):
        return [(to_alias(real), real)]
    if os.path.isdir(real):
        return [(to_alias(f), f) for f in walk(real)]
    return [(to_alias(f), f) for f in walk(os.path.dirname(real), prefix=real)]


def hits_in(alias, real, rx, notes):
    """(kind, number, snippet) per hit: one per PDF page, one per text line."""
    ext = os.path.splitext(alias)[1].lower()
    if ext == ".pptx":
        notes.append(f"skipped pptx (slides are not searched): {alias}")
        return
    if ext == ".pdf":
        if real is None:
            return
        import pypdf
        try:
            reader = pypdf.PdfReader(real)
            pages = [(p.extract_text() or "") for p in reader.pages]
        except Exception as exc:
            notes.append(f"not opened ({type(exc).__name__}): {alias}")
            return
        for n, text in enumerate(pages, 1):
            flat = " ".join(text.split())
            m = rx.search(flat)
            if m:
                start = max(0, m.start() - 40)
                yield "p", n, flat[start:start + SNIPPET]
        return
    if ext not in TEXT_EXT:
        return
    try:
        data = a2_blob(alias) if real is None else Path(real).read_bytes()
        text = data.decode("utf-8")
    except (SystemExit, OSError, UnicodeDecodeError):
        notes.append(f"not opened: {alias}")
        return
    for n, line in enumerate(text.splitlines(), 1):
        if rx.search(line):
            yield "L", n, line.strip()[:SNIPPET]


def find(argv):
    pattern, srcs, everything, i = None, [], False, 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--all":
            everything = True
        elif arg == "--src" and i + 1 < len(argv):
            i += 1
            srcs.append(argv[i])
        elif pattern is None and not arg.startswith("--"):
            pattern = arg
        else:
            sys.exit('usage: course_source.py find "<regex>" [--src "<alias prefix>"]... [--all]')
        i += 1
    if pattern is None:
        sys.exit('usage: course_source.py find "<regex>" [--src "<alias prefix>"]... [--all]')
    try:
        rx = re.compile(pattern, re.IGNORECASE)
    except re.error as exc:
        sys.exit(f"invalid regex ({exc})")

    sources = []
    if srcs or everything:
        for prefix in srcs:
            sources += src_files(prefix)
        if everything:
            for root in CORPUS:
                real = expand(root)
                if real and os.path.isdir(real):
                    sources += [(to_alias(f), f) for f in walk(real)]
    else:
        for alias in register_sources():
            sources.append((alias, None if a2_split(alias) else expand(alias)))

    notes, shown, total, done = [], [], 0, set()
    for alias, real in sources:
        if alias in done:
            continue
        done.add(alias)
        tag = " [aid]" if alias.startswith(SLIDES) else ""
        for kind, n, snippet in hits_in(alias, real, rx, notes):
            total += 1
            if len(shown) < FIND_LIMIT:
                shown.append(f"{alias}:{kind}{n}{tag}  {snippet}")
    for line in shown:
        print(line)
    for note in notes:
        print(f"note: {note}")
    print(f"total: {total} hit{'s' if total != 1 else ''}" + (f" (first {FIND_LIMIT} shown)" if total > FIND_LIMIT else ""))


# ---- verify and hash -------------------------------------------------------------------------


def verify(argv):
    out = bash("check_sources")
    if out:
        print(out)


def hash_line(argv):
    if len(argv) != 1:
        sys.exit('usage: course_source.py hash "<alias>"')
    print(f"{hashlib.sha256(source_bytes(argv[0])).hexdigest()}  {argv[0]}")


VERBS = {"toc": toc, "find": find, "verify": verify, "hash": hash_line}


def main(argv):
    if not argv:
        sys.exit(__doc__)
    if argv[0] in VERBS:
        return VERBS[argv[0]](argv[1:])
    if a2_split(argv[0]):
        if len(argv) > 1:
            sys.exit("not opened (A2 content is text; pages apply to PDFs only)")
        print(numbered(a2_blob(argv[0])))
        return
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

#!/usr/bin/env python3
"""Append-only project journal. The only supported way to write it.

    scripts/journal.py add --type decision --title T --decision D --reason R [--adr docs/adr/0001-x.md] [--stage N]
    scripts/journal.py add --type issue --title T --body B [--ticket N] [--stage N]
    scripts/journal.py add --type ai-correction --ticket N --produced P --fault F \
        --fix-sha SHA --found-by {review-agent|human} [--stage N]

Entries get sequential IDs per type (D-0001, I-0001, X-0001), derived from the
file itself, so there are no state files. Stdlib only. Exit 0 on success,
2 on invalid input.
"""
import argparse
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

DEFAULT_JOURNAL = Path(__file__).resolve().parent.parent / "_internal" / "docs" / "project-journal.md"
TYPES = {"decision": "D", "issue": "I", "ai-correction": "X"}
FOUND_BY = ("review-agent", "human")
HEADER = (
    "# Project journal\n\n"
    "Written only through `scripts/journal.py add`. Do not edit by hand.\n"
)
SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")


class JournalError(ValueError):
    pass


def _clean(value, name):
    value = " ".join((value or "").split())
    if not value:
        raise JournalError(f"--{name} is required and must not be empty")
    return value


def _ticket(value):
    m = re.fullmatch(r"#?(\d+)", (value or "").strip())
    if not m:
        raise JournalError("--ticket must be an issue number such as 12 or #12")
    return f"#{int(m.group(1))}"


def build_fields(args):
    """Return the ordered (label, value) fields for the entry, or raise JournalError."""
    t = args.type
    if t == "decision":
        fields = [
            ("Title", _clean(args.title, "title")),
            ("Decision", _clean(args.decision, "decision")),
            ("Reason", _clean(args.reason, "reason")),
        ]
        if args.adr:
            fields.append(("ADR", _clean(args.adr, "adr")))
    elif t == "issue":
        fields = [("Title", _clean(args.title, "title")), ("Body", _clean(args.body, "body"))]
        if args.ticket:
            fields.append(("Ticket", _ticket(args.ticket)))
    else:  # ai-correction: all five are mandatory
        sha = _clean(args.fix_sha, "fix-sha").lower()
        if not SHA_RE.match(sha):
            raise JournalError("--fix-sha must be a 7-40 character hex commit SHA")
        if args.found_by not in FOUND_BY:
            raise JournalError("--found-by must be 'review-agent' or 'human'")
        fields = [
            ("Ticket", _ticket(args.ticket)),
            ("Produced", _clean(args.produced, "produced")),
            ("Fault", _clean(args.fault, "fault")),
            ("Fix SHA", sha),
            ("Found by", args.found_by),
        ]
    if args.stage is not None:
        fields.insert(0, ("Stage", str(args.stage)))
    return fields


def next_id(text, prefix):
    nums = [int(n) for n in re.findall(rf"^## {prefix}-(\d{{4}})\b", text, re.M)]
    return f"{prefix}-{(max(nums) if nums else 0) + 1:04d}"


def add_entry(path, args, now=None):
    fields = build_fields(args)
    path = Path(path)
    text = path.read_text() if path.exists() else HEADER
    entry_id = next_id(text, TYPES[args.type])
    now = now or datetime.now(ZoneInfo("America/Toronto"))
    lines = [f"## {entry_id} · {args.type} · {now:%Y-%m-%d %H:%M}", ""]
    lines += [f"- **{label}:** {value}" for label, value in fields]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip("\n") + "\n\n" + "\n".join(lines) + "\n")
    return entry_id


def make_parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("add", help="append one entry")
    a.add_argument("--type", required=True, choices=sorted(TYPES))
    a.add_argument("--journal", default=str(DEFAULT_JOURNAL), help=argparse.SUPPRESS)
    a.add_argument("--stage", type=int)
    a.add_argument("--title")
    a.add_argument("--decision")
    a.add_argument("--reason")
    a.add_argument("--adr")
    a.add_argument("--body")
    a.add_argument("--ticket")
    a.add_argument("--produced")
    a.add_argument("--fault")
    a.add_argument("--fix-sha")
    a.add_argument("--found-by")
    return p


def main(argv=None):
    args = make_parser().parse_args(argv)
    try:
        print(add_entry(args.journal, args))
    except JournalError as e:
        print(f"journal: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

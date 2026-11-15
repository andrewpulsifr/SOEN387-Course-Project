"""Tests for scripts/alignment-checks.sh, the driver's class-alignment pre-flight and gate."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest

LIB = Path(__file__).resolve().parents[1] / "scripts" / "alignment-checks.sh"


def run(snippet, cwd, env=None):
    full_env = {**os.environ, **(env or {})}
    return subprocess.run(["bash", "-c", f'. "{LIB}"; {snippet}'], cwd=cwd, env=full_env,
                          capture_output=True, text=True)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_check_sources_warns_but_never_fails(tmp_path):
    src = tmp_path / "milestone"
    src.mkdir()
    good, changed = src / "good.pdf", src / "changed.pdf"
    good.write_bytes(b"good")
    changed.write_bytes(b"now different")
    register = tmp_path / "register.sha256"
    register.write_text(
        "# comment line\n\n"
        f"{sha(good)}  <Milestone>/good.pdf\n"
        f"{hashlib.sha256(b'original').hexdigest()}  <Milestone>/changed.pdf\n"
        f"{'0' * 64}  <Milestone>/absent.pdf\n"
    )
    r = run("check_sources", tmp_path, {"ALIGN_REGISTER": str(register), "ALIGN_MILESTONE": str(src)})
    assert r.returncode == 0
    assert r.stdout.splitlines() == ["changed: <Milestone>/changed.pdf", "missing: <Milestone>/absent.pdf"]


def test_check_sources_silent_when_all_match(tmp_path):
    f = tmp_path / "a.py"
    f.write_text("x = 1\n")
    register = tmp_path / "register.sha256"
    register.write_text(f"{sha(f)}  <Milestone>/a.py\n")
    r = run("check_sources", tmp_path, {"ALIGN_REGISTER": str(register), "ALIGN_MILESTONE": str(tmp_path)})
    assert (r.returncode, r.stdout) == (0, "")


def stub_gh(tmp_path, comments, pages=1, fail=False):
    """A fake gh that prints the comments API as JSON, split into `pages` concatenated arrays."""
    gh = tmp_path / "gh"
    if fail:
        gh.write_text("#!/usr/bin/env bash\nexit 1\n")
    else:
        data = [{"created_at": t, "body": b} for t, b in comments]
        size = max(1, -(-len(data) // pages))
        chunks = [data[i:i + size] for i in range(0, len(data), size)] or [[]]
        out = tmp_path / "comments.json"
        out.write_text("".join(json.dumps(c) for c in chunks))
        gh.write_text(f'#!/usr/bin/env bash\ncat "{out}"\n')
    gh.chmod(0o755)
    return str(gh)


CLAIM = ("2026-11-15T01:00:00Z", "claimed by claude")


@pytest.mark.parametrize("comments, rc", [
    ([CLAIM, ("2026-11-15T01:05:00Z", "Class alignment\nOpened: x yes")], 0),
    ([CLAIM, ("2026-11-15T01:05:00Z", "**Class alignment**\nOpened: x yes")], 0),
    ([CLAIM, ("2026-11-15T01:05:00Z", "## Class alignment:\r\nOpened: x yes")], 0),
    ([CLAIM, ("2026-11-15T01:05:00Z", "```\nClass alignment\nOpened: x yes\n```")], 0),
    ([("2026-11-15T00:30:00Z", "Class alignment"), CLAIM], 1),
    ([CLAIM, ("2026-11-15T01:05:00Z", "Class alignment notes are pending")], 1),
    ([CLAIM], 1),
])
def test_alignment_comment_must_follow_latest_claim(tmp_path, comments, rc):
    r = run("alignment_comment_ok 7", tmp_path, {"GH": stub_gh(tmp_path, comments)})
    assert r.returncode == rc


def test_alignment_comment_reads_all_pages(tmp_path):
    comments = [CLAIM, ("2026-11-15T01:02:00Z", "noise"), ("2026-11-15T01:05:00Z", "Class alignment")]
    r = run("alignment_comment_ok 7", tmp_path, {"GH": stub_gh(tmp_path, comments, pages=3)})
    assert r.returncode == 0


def test_alignment_comment_gh_failure_is_a_tool_error(tmp_path):
    r = run("alignment_comment_ok 7", tmp_path, {"GH": stub_gh(tmp_path, [], fail=True)})
    assert r.returncode == 2


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def test_alignment_journal_entry_matches_exact_ticket(tmp_path):
    journal = tmp_path / "_internal" / "docs" / "project-journal.md"
    journal.parent.mkdir(parents=True)
    journal.write_text("# Journal\n")
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "add", "-A")
    git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "start")
    start = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tmp_path, capture_output=True, text=True).stdout.strip()
    journal.write_text("# Journal\n\n## D-0001 · decision · x\n\n- **Title:** Class alignment #12\n")
    git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qam", "work")
    assert run(f"alignment_journal_ok 12 {start}", tmp_path).returncode == 0
    assert run(f"alignment_journal_ok 1 {start}", tmp_path).returncode != 0


HELPER = LIB.parent / "course_source.py"


def helper(*args, env=None):
    return subprocess.run(["python3", str(HELPER), *args], env={**os.environ, **(env or {})},
                          capture_output=True, text=True)


def test_course_source_prints_resolved_path(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n")
    r = helper("<Milestone>/a.py", env={"ALIGN_MILESTONE": str(tmp_path)})
    assert (r.returncode, r.stdout.strip()) == (0, str(tmp_path / "a.py"))


def test_course_source_missing_is_a_not_opened_reason(tmp_path):
    r = helper("<Milestone>/absent.pdf", "1", env={"ALIGN_MILESTONE": str(tmp_path)})
    assert r.returncode == 1 and r.stderr.startswith("not opened (")


def test_course_source_extracts_pdf_page_text(tmp_path):
    pypdf = pytest.importorskip("pypdf")
    w = pypdf.PdfWriter()
    w.add_blank_page(72, 72)
    w.write(tmp_path / "blank.pdf")
    r = helper("<Milestone>/blank.pdf", "1", env={"ALIGN_MILESTONE": str(tmp_path)})
    assert r.returncode == 0 and "--- page 1 ---" in r.stdout
    assert helper("<Milestone>/blank.pdf", "2", env={"ALIGN_MILESTONE": str(tmp_path)}).returncode == 1

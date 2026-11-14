import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import journal  # noqa: E402

SCRIPT = ROOT / "scripts" / "journal.py"
SHA = "a1b2c3d4e5f6"


def run(journal_path, *argv):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "add", "--journal", str(journal_path), *argv],
        capture_output=True, text=True,
    )


@pytest.fixture
def jpath(tmp_path):
    return tmp_path / "docs" / "project-journal.md"


def correction(**over):
    base = dict(ticket="12", produced="a handler", fault="no lock", fix_sha=SHA, found_by="human")
    base.update(over)
    argv = ["--type", "ai-correction"]
    for k, v in base.items():
        if v is not None:
            argv += ["--" + k.replace("_", "-"), v]
    return argv


def test_decision_creates_file_with_header_and_id(jpath):
    r = run(jpath, "--type", "decision", "--title", "Use Flask", "--decision", "Flask",
            "--reason", "Assignment 2", "--adr", "docs/adr/0001-flask.md", "--stage", "0")
    assert r.returncode == 0 and r.stdout.strip() == "D-0001"
    text = jpath.read_text()
    assert text.startswith("# Project journal")
    assert "## D-0001 · decision" in text
    assert "- **ADR:** docs/adr/0001-flask.md" in text and "- **Stage:** 0" in text


def test_ids_increment_per_type(jpath):
    run(jpath, "--type", "issue", "--title", "t", "--body", "b")
    r = run(jpath, "--type", "issue", "--title", "t2", "--body", "b2", "--ticket", "#7")
    assert r.stdout.strip() == "I-0002"
    r = run(jpath, *correction())
    assert r.stdout.strip() == "X-0001"
    assert "- **Ticket:** #7" in jpath.read_text()


def test_append_only_preserves_existing_content(jpath):
    run(jpath, "--type", "issue", "--title", "first", "--body", "b")
    before = jpath.read_text()
    run(jpath, "--type", "issue", "--title", "second", "--body", "b")
    assert jpath.read_text().startswith(before.rstrip("\n"))


@pytest.mark.parametrize("missing", ["ticket", "produced", "fault", "fix_sha", "found_by"])
def test_ai_correction_requires_all_five(jpath, missing):
    r = run(jpath, *correction(**{missing: None}))
    assert r.returncode == 2 and not jpath.exists()


@pytest.mark.parametrize("over", [{"found_by": "robot"}, {"fix_sha": "xyz"}, {"fix_sha": "abc"},
                                  {"ticket": "twelve"}, {"fault": "   "}])
def test_ai_correction_rejects_bad_values(jpath, over):
    r = run(jpath, *correction(**over))
    assert r.returncode == 2 and "journal:" in r.stderr and not jpath.exists()


def test_ai_correction_entry_content(jpath):
    run(jpath, *correction(fix_sha=SHA.upper(), found_by="review-agent"))
    text = jpath.read_text()
    for s in ("- **Ticket:** #12", "- **Produced:** a handler", "- **Fault:** no lock",
              f"- **Fix SHA:** {SHA}", "- **Found by:** review-agent"):
        assert s in text


def test_decision_requires_reason(jpath):
    r = run(jpath, "--type", "decision", "--title", "t", "--decision", "d")
    assert r.returncode == 2


def test_rejects_unknown_type(jpath):
    assert run(jpath, "--type", "note", "--title", "t").returncode != 0


def test_multiline_values_collapse_to_one_line(jpath):
    run(jpath, "--type", "issue", "--title", "t", "--body", "line one\nline two")
    assert "- **Body:** line one line two" in jpath.read_text()

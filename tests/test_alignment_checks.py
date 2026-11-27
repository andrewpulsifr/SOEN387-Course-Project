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


# ---- toc, find, verify, hash and the <A2> pin (docs/agents/class-alignment.md) ----------------


def text_pdf(path, pages):
    """Write a small PDF whose page i shows the lines pages[i] (Helvetica, one line each)."""
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", None, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for lines in pages:
        body = "BT /F1 12 Tf 14 TL 40 700 Td " + " ".join(
            "(" + ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") ' " for ln in lines) + "ET"
        stream = body.encode("latin-1")
        objs.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
        content = len(objs)
        objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents %d 0 R "
                    b"/Resources << /Font << /F1 3 0 R >> >> >>" % content)
        kids.append(b"%d 0 R" % len(objs))
    objs[1] = b"<< /Type /Pages /Kids [" + b" ".join(kids) + b"] /Count %d >>" % len(pages)
    out, offsets = b"%PDF-1.4\n", []
    for i, obj in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (i, obj)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    Path(path).write_bytes(out)


def milestone(tmp_path):
    """A temp <Milestone> folder plus the env that points the helper at it and at a register in tmp."""
    folder = tmp_path / "milestone"
    folder.mkdir()
    return folder, {"ALIGN_MILESTONE": str(folder), "ALIGN_REGISTER": str(tmp_path / "register.sha256")}


def test_toc_uses_bookmarks_that_resolve_to_distinct_pages(tmp_path):
    pypdf = pytest.importorskip("pypdf")
    folder, env = milestone(tmp_path)
    w = pypdf.PdfWriter()
    for _ in range(4):
        w.add_blank_page(72, 72)
    w.add_outline_item("Intro", 0)
    parent = w.add_outline_item("Design", 1)
    w.add_outline_item("Detail", 2, parent=parent)
    w.add_outline_item("Wrap-up", 3)
    w.write(folder / "book.pdf")
    r = helper("toc", "<Milestone>/book.pdf", env=env)
    assert r.returncode == 0
    assert r.stdout.splitlines() == ["p1\tIntro", "p2\tDesign", "p3\t  Detail", "p4\tWrap-up"]


def test_toc_scans_headings_when_bookmarks_are_missing_or_all_on_page_one(tmp_path):
    pytest.importorskip("pypdf")
    folder, env = milestone(tmp_path)
    text_pdf(folder / "notes.pdf", [
        ["Chapter 9", "9.1 The operation no transaction can hold", "Chapter 12 problem sets are due later."],
        ["9.2 The outbox", "9.2 (continued) The outbox again", "Listing 9.3: storage.py, the unit of work",
         "Listing 9.3 shows the unit of work in use.", "1.5 seconds is the timeout"],
        ["9.6 Every failure point", "Chapter 12"],
    ])
    r = helper("toc", "<Milestone>/notes.pdf", env=env)
    assert r.returncode == 0
    assert r.stdout.splitlines() == [
        "p1\tChapter 9",
        "p1\t9.1 The operation no transaction can hold",
        "p2\t9.2 The outbox",
        "p2\tListing 9.3: storage.py, the unit of work",
        "p3\t9.6 Every failure point",
        "p3\tChapter 12",
    ]


def test_toc_output_is_capped_at_80_lines(tmp_path):
    pytest.importorskip("pypdf")
    folder, env = milestone(tmp_path)
    text_pdf(folder / "long.pdf", [[f"Chapter {n}"] for n in range(1, 4)] +
             [[f"{c}.{s} Section {c} {s}" for s in range(1, 21)] for c in range(1, 8)])
    r = helper("toc", "<Milestone>/long.pdf", env=env)
    lines = r.stdout.splitlines()
    assert len(lines) <= 80 and lines[-1].startswith("... ")
    assert "p1\tChapter 1" in lines


def test_toc_missing_source_is_a_not_opened_reason(tmp_path):
    folder, env = milestone(tmp_path)
    r = helper("toc", "<Milestone>/absent.pdf", env=env)
    assert r.returncode == 1 and r.stderr.startswith("not opened (")


def find_fixture(tmp_path):
    folder, env = milestone(tmp_path)
    (folder / "a.py").write_text("import os\n# Skip Locked rows\nx = 1\n")
    (folder / "b.md").write_text("nothing here\n")
    return folder, env


def test_find_prints_alias_locator_and_snippet_with_a_total(tmp_path):
    pytest.importorskip("pypdf")
    folder, env = find_fixture(tmp_path)
    text_pdf(folder / "n.pdf", [["intro"], ["FOR UPDATE SKIP LOCKED lets many workers", "run together"]])
    r = helper("find", "skip.locked", "--src", "<Milestone>/", env=env)
    assert r.returncode == 0
    assert r.stdout.splitlines() == [
        "<Milestone>/a.py:L2  # Skip Locked rows",
        "<Milestone>/n.pdf:p2  FOR UPDATE SKIP LOCKED lets many workers run together",
        "total: 2 hits",
    ]


def test_find_accepts_bare_notes_folder_alias(tmp_path):
    drive = tmp_path / "drive"
    notes = drive / "ChatGPT Workspace" / "10-course-notes"
    notes.mkdir(parents=True)
    (notes / "ch9.md").write_text("transactional outbox\n")
    (notes.parent / "outside.md").write_text("outbox\n")

    result = helper("find", "outbox", "--src", "<Notes>", env={"ALIGN_DRIVE": str(drive)})

    assert result.returncode == 0
    assert result.stdout.splitlines() == [
        "<Notes>/ch9.md:L1  transactional outbox",
        "total: 1 hit",
    ]


def test_find_defaults_to_registered_sources_and_src_narrows_by_name_prefix(tmp_path):
    folder, env = find_fixture(tmp_path)
    (folder / "c.py").write_text("skip locked again\n")
    Path(env["ALIGN_REGISTER"]).write_text(f"{sha(folder / 'a.py')}  <Milestone>/a.py\n")
    assert helper("find", "skip.locked", env=env).stdout.splitlines() == [
        "<Milestone>/a.py:L2  # Skip Locked rows", "total: 1 hit"]
    both = helper("find", "skip.locked", "--src", "<Milestone>/a", "--src", "<Milestone>/c", env=env)
    assert both.stdout.splitlines() == [
        "<Milestone>/a.py:L2  # Skip Locked rows", "<Milestone>/c.py:L1  skip locked again", "total: 2 hits"]
    assert helper("find", "skip.locked", "--src", "<Milestone>/b", env=env).stdout == "total: 0 hits\n"


def test_find_caps_hits_at_40_and_truncates_snippets(tmp_path):
    folder, env = milestone(tmp_path)
    (folder / "many.txt").write_text("".join(f"hit {n} " + "x" * 300 + "\n" for n in range(50)))
    r = helper("find", "hit", "--src", "<Milestone>/", env=env)
    lines = r.stdout.splitlines()
    assert len(lines) == 41 and lines[-1] == "total: 50 hits (first 40 shown)"
    assert lines[0].startswith("<Milestone>/many.txt:L1  hit 0 xxx") and len(lines[0].split("  ", 1)[1]) == 160


def test_find_skips_vendored_and_review_folders(tmp_path):
    folder, env = milestone(tmp_path)
    for skipped in (".venv", "site-packages", "__pycache__", "90-review-needed", "versions"):
        (folder / "pkg" / skipped).mkdir(parents=True)
        (folder / "pkg" / skipped / "m.py").write_text("needle\n")
    (folder / "pkg" / "kept.py").write_text("needle\n")
    r = helper("find", "needle", "--src", "<Milestone>/", env=env)
    assert r.stdout.splitlines() == ["<Milestone>/pkg/kept.py:L1  needle", "total: 1 hit"]


def test_find_all_searches_the_corpus_tags_slides_and_notes_skipped_pptx(tmp_path):
    pytest.importorskip("pypdf")
    kb = tmp_path / "drive" / "ChatGPT Workspace"
    (kb / "10-course-notes").mkdir(parents=True)
    (kb / "20-lecture-slides").mkdir()
    ref = kb / "40-code-examples" / "EnterpriseApplicationDesign_CodeBase-main"
    (ref / "chapter9").mkdir(parents=True)
    (ref / ".venv" / "lib").mkdir(parents=True)
    text_pdf(kb / "10-course-notes" / "notes_ch9_en.pdf", [["outbox rows"], ["use SKIP LOCKED here"]])
    text_pdf(kb / "20-lecture-slides" / "Ch9 slides.pdf", [["SKIP LOCKED slide"]])
    (kb / "20-lecture-slides" / "Ch3.pptx").write_bytes(b"not a real deck")
    (ref / "chapter9" / "worker.py").write_text("q.with_for_update(skip_locked=True)\n")
    (ref / ".venv" / "lib" / "x.py").write_text("skip_locked = 1\n")
    r = helper("find", "skip.locked", "--all", env={"ALIGN_DRIVE": str(tmp_path / "drive"),
                                                    "ALIGN_REGISTER": str(tmp_path / "none")})
    assert r.returncode == 0
    assert r.stdout.splitlines() == [
        "<Notes>/notes_ch9_en.pdf:p2  use SKIP LOCKED here",
        "<KB>/20-lecture-slides/Ch9 slides.pdf:p1 [aid]  SKIP LOCKED slide",
        "<Ref>/chapter9/worker.py:L1  q.with_for_update(skip_locked=True)",
        "note: skipped pptx (slides are not searched): <KB>/20-lecture-slides/Ch3.pptx",
        "total: 3 hits",
    ]


def test_find_runs_from_any_folder_and_reads_the_repo_register(tmp_path):
    r = subprocess.run(["python3", str(HELPER), "find", "zzz-no-such-text"], cwd=tmp_path,
                       capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.splitlines()[-1] == "total: 0 hits"


def test_verify_prints_one_line_per_problem_and_exits_zero(tmp_path):
    folder, env = milestone(tmp_path)
    (folder / "good.py").write_text("ok\n")
    (folder / "changed.py").write_text("new\n")
    Path(env["ALIGN_REGISTER"]).write_text(
        f"{sha(folder / 'good.py')}  <Milestone>/good.py\n"
        f"{hashlib.sha256(b'old').hexdigest()}  <Milestone>/changed.py\n"
        f"{'0' * 64}  <Milestone>/absent.py\n")
    r = helper("verify", env=env)
    assert r.returncode == 0
    assert r.stdout.splitlines() == ["changed: <Milestone>/changed.py", "missing: <Milestone>/absent.py"]
    Path(env["ALIGN_REGISTER"]).write_text(f"{sha(folder / 'good.py')}  <Milestone>/good.py\n")
    assert (helper("verify", env=env).returncode, helper("verify", env=env).stdout) == (0, "")


def test_hash_prints_a_ready_register_line(tmp_path):
    folder, env = milestone(tmp_path)
    (folder / "a.py").write_text("x = 1\n")
    r = helper("hash", "<Milestone>/a.py", env=env)
    assert (r.returncode, r.stdout) == (0, f"{sha(folder / 'a.py')}  <Milestone>/a.py\n")
    assert helper("hash", "<Milestone>/absent.py", env=env).returncode == 1


def a2_repo(tmp_path):
    """A temp A2 checkout: f.txt committed twice, plus an untracked and an ignored file. Returns (env, rev1, rev2)."""
    repo = tmp_path / "a2"
    repo.mkdir()
    ident = ["-c", "user.name=t", "-c", "user.email=nobody", "-c", "commit.gpgsign=false"]
    git(repo, "init", "-q", "-b", "main")
    (repo / "f.txt").write_text("one\ntwo\n")
    git(repo, *ident, "add", "-A")
    git(repo, *ident, "commit", "-qm", "v1")
    (repo / "f.txt").write_text("one\nCHANGED\n")
    git(repo, *ident, "commit", "-qam", "v2")
    (repo / "untracked.txt").write_text("not committed\n")
    revs = subprocess.run(["git", "rev-list", "--reverse", "HEAD"], cwd=repo, capture_output=True, text=True)
    rev1, rev2 = revs.stdout.split()
    return {"ALIGN_A2": str(repo), "ALIGN_REGISTER": str(tmp_path / "register.sha256")}, rev1, rev2


def test_a2_at_rev_prints_numbered_lines_from_git(tmp_path):
    env, rev1, rev2 = a2_repo(tmp_path)
    r = helper(f"<A2>@{rev1}/f.txt", env=env)
    assert (r.returncode, r.stdout) == (0, "     1\tone\n     2\ttwo\n")
    assert helper(f"<A2>@{rev2[:7]}/f.txt", env=env).stdout == "     1\tone\n     2\tCHANGED\n"


def test_a2_without_rev_reads_the_pin_not_the_working_tree(tmp_path):
    env, rev1, rev2 = a2_repo(tmp_path)
    (Path(env["ALIGN_A2"]) / "f.txt").write_text("edited after the commit\n")
    r = helper("<A2>/f.txt", env={**env, "ALIGN_A2_PIN": rev1})
    assert r.stdout == "     1\tone\n     2\ttwo\n"


def test_a2_unversioned_path_is_not_opened_and_exits_one(tmp_path):
    env, rev1, _ = a2_repo(tmp_path)
    for alias in ("<A2>/untracked.txt", f"<A2>@{rev1}/untracked.txt", "<A2>/_internal/notes.md"):
        r = helper(alias, env={**env, "ALIGN_A2_PIN": rev1})
        assert r.returncode == 1 and r.stderr.strip() == "not opened (A2 path is git-ignored or unversioned)"
    assert helper("<A2>@nosuchrev/f.txt", env=env).returncode == 1


def test_a2_hash_and_check_sources_use_the_pinned_blob(tmp_path):
    env, rev1, rev2 = a2_repo(tmp_path)
    env = {**env, "ALIGN_A2_PIN": rev1}
    v1 = hashlib.sha256(b"one\ntwo\n").hexdigest()
    assert helper("hash", "<A2>/f.txt", env=env).stdout == f"{v1}  <A2>/f.txt\n"
    assert helper("hash", f"<A2>@{rev2}/f.txt", env=env).stdout.split()[0] != v1
    register = Path(env["ALIGN_REGISTER"])
    register.write_text(f"{v1}  <A2>/f.txt\n{v1}  <A2>@{rev1}/f.txt\n")
    assert helper("verify", env=env).stdout == ""
    register.write_text(f"{v1}  <A2>@{rev2}/f.txt\n{v1}  <A2>/untracked.txt\n")
    assert helper("verify", env=env).stdout.splitlines() == [f"changed: <A2>@{rev2}/f.txt", "missing: <A2>/untracked.txt"]


def test_kb_alias_expands_under_the_drive_folder(tmp_path):
    (tmp_path / "ChatGPT Workspace" / "00-course-admin").mkdir(parents=True)
    (tmp_path / "ChatGPT Workspace" / "00-course-admin" / "x.txt").write_text("x\n")
    r = helper("<KB>/00-course-admin/x.txt", env={"ALIGN_DRIVE": str(tmp_path)})
    assert (r.returncode, r.stdout.strip()) == (0, str(tmp_path / "ChatGPT Workspace" / "00-course-admin" / "x.txt"))


def test_ch8_alias_still_expands(tmp_path):
    (tmp_path / "chapter8.pdf").write_bytes(b"x")
    r = helper("<Ch8>/chapter8.pdf", env={"ALIGN_CH8": str(tmp_path)})
    assert (r.returncode, r.stdout.strip()) == (0, str(tmp_path / "chapter8.pdf"))

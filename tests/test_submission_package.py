"""The submission zip built from HEAD carries the runnable demo and only submitted docs (#30).

Builds the archive with `scripts/package_submission.sh`'s exact `git archive`
command into a temporary directory, from the committed tree, then checks it:
every runtime UI, demo and Swagger asset is inside; the supporting material in
`.gitattributes` is outside; and no link in a submitted document resolves to
anything that is not in the zip. Supporting tooling: export-ignored itself.
"""

from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import zipfile

import pytest

REPO = Path(__file__).resolve().parent.parent
PREFIX = "clearfolio/"
RUNTIME = [
    "Dockerfile", "compose.yaml", "compose.demo.yaml", ".env.example", "requirements.txt",
    "contracts/clearfolio-openapi.yaml", "clearfolio/fixtures/prices-v1.json",
    "clearfolio/fixtures/prices-demo-v2.json", "scripts/demo.py", "scripts/demo_curl.sh",
    "scripts/run_restart.py", "scripts/check_dod.py",
    "docs/workspace-demo.md",
    "docs/adr/0011-demo-sign-in-and-session-isolation.md",
    "docs/adr/0012-shared-group-write-permission.md",
    "docs/adr/0013-proposal-revisions-and-review-history.md",
]
SUBMITTED_DOCS = ["README.md", "GLOSSARY.md"]
EXCLUDED_PREFIXES = ("_internal/", "docs/agents/", ".claude/")
EXCLUDED_FILES = {"AGENTS.md", "CLAUDE.md", "scripts/journal.py", "scripts/run-tickets.sh",
                  "scripts/package_submission.sh", "scripts/course_source.py",
                  "tests/test_submission_package.py"}
LINK = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)|href=\"([^\"]+)\"")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
# `tests/run_races.py`, `docs/adr/` ... but not course aliases such as `<Ref>/chapter7/x.py`.
CODE_PATH = re.compile(r"`((?:[A-Za-z0-9_.\-]+/)+(?:[A-Za-z0-9_.\-]+\.(?:py|md|yaml|yml|sh|"
                       r"json|sql|js|css|html|txt|svg))?)`")


def tracked(prefix):
    out = subprocess.run(["git", "ls-files", "--", prefix], cwd=REPO, check=True,
                         capture_output=True, text=True).stdout
    return out.split()


@pytest.fixture(scope="module")
def archive(tmp_path_factory):
    script = (REPO / "scripts" / "package_submission.sh").read_text(encoding="utf-8")
    assert 'git archive --format=zip --prefix=clearfolio/ -o "$out" "$rev"' in script
    out = tmp_path_factory.mktemp("package") / "clearfolio-submission.zip"
    subprocess.run(["git", "archive", "--format=zip", f"--prefix={PREFIX}", "-o", str(out),
                    "HEAD"], cwd=REPO, check=True)
    with zipfile.ZipFile(out) as zf:
        names = {n.removeprefix(PREFIX) for n in zf.namelist() if not n.endswith("/")}
        docs = {n: zf.read(PREFIX + n).decode("utf-8") for n in names if n.endswith(".md")}
    return names, docs


def test_runtime_ui_demo_and_swagger_assets_are_inside(archive):
    names, _ = archive
    expected = (RUNTIME + tracked("frontend") + tracked("clearfolio/static")
                + tracked("clearfolio/db/migrations"))
    assert {"frontend/index.html", "clearfolio/static/swagger-ui/swagger-ui-bundle.js"} <= set(
        expected)
    assert [path for path in expected if path not in names] == []
    assert [p for p in tracked("clearfolio") if p not in names] == []  # the whole service


def test_submitted_docs_are_inside(archive):
    names, _ = archive
    docs = SUBMITTED_DOCS + [p for p in tracked("docs") if p.endswith(".md")
                             and not p.startswith("docs/agents/")]
    assert any(p.startswith("docs/adr/") for p in docs)
    assert [p for p in docs if p not in names] == []


def test_supporting_material_is_outside(archive):
    names, _ = archive
    assert [n for n in names if n.startswith(EXCLUDED_PREFIXES) or n in EXCLUDED_FILES] == []


def test_no_submitted_document_links_outside_the_zip(archive):
    names, docs = archive
    directories = {str(PurePosixPath(n).parent) for n in names}
    broken, checked = [], 0
    for name, body in docs.items():
        for match in LINK.finditer(COMMENT.sub("", body)):
            target = (match.group(1) or match.group(2)).split("#")[0]
            if not target or re.match(r"^[a-z]+:", target):  # anchors and absolute URLs
                continue
            checked += 1
            path = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
            if path not in names and path.rstrip("/") not in directories:
                broken.append((name, target))
        # Repository paths named in backticks are references too; they resolve from the root.
        for path in CODE_PATH.findall(COMMENT.sub("", body)):
            checked += 1
            if path not in names and path.rstrip("/") not in directories:
                broken.append((name, path))
    assert checked > 10, checked  # the submitted docs do cite files; the check is not vacuous
    assert broken == []


def test_excluded_material_is_named_only_inside_html_comments(archive):
    _, docs = archive
    excluded = re.compile(r"_internal/|docs/agents/|\bAGENTS\.md|\bCLAUDE\.md|journal\.py|"
                          r"run-tickets\.sh|package_submission\.sh|course_source\.py")
    assert any(excluded.search(body) for body in docs.values())  # comments do cite them
    assert [n for n, body in docs.items() if excluded.search(COMMENT.sub("", body))] == []

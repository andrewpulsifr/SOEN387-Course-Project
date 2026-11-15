"""Tests for scripts/run-tickets.sh, run in a throwaway repo with stub gh and claude binaries."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
N = 7

FAKE_GH = r"""#!/usr/bin/env bash
# Stub gh. State in $FAKE_STATE: queue, labels.N, comments.N (JSON lines), closed.N
st="$FAKE_STATE"
case "$1 $2" in
  "issue list") cat "$st/queue" 2>/dev/null; exit 0 ;;
  "issue view") n="$3"
    case "$*" in
      *"--json number"*) echo "{\"number\":$n}" ;;
      *"--json labels"*) cat "$st/labels.$n" 2>/dev/null ;;
      *"--json state"*) [ -f "$st/closed.$n" ] && echo CLOSED || echo OPEN ;;
    esac; exit 0 ;;
  "issue edit") n="$3"; shift 3; f="$st/labels.$n"; touch "$f"
    while [ $# -gt 0 ]; do case "$1" in
      --add-label) echo "$(cat "$f") $2" | xargs > "$f.t"; mv "$f.t" "$f"; shift ;;
      --remove-label) tr ' ' '\n' < "$f" | grep -vx "$2" | xargs > "$f.t"; mv "$f.t" "$f"; shift ;;
    esac; shift; done; exit 0 ;;
  "issue comment") n="$3"; body=""; shift 3
    while [ $# -gt 0 ]; do case "$1" in --body) body="$2"; shift ;; --body-file) body="$(cat)"; shift ;; esac; shift; done
    python3 -c 'import json,sys,time; print(json.dumps({"body": sys.argv[1], "created_at": "%.6f" % time.time()}))' "$body" >> "$st/comments.$n"
    exit 0 ;;
  "issue close") touch "$st/closed.$3"; exit 0 ;;
  "api --paginate") n="$(echo "$3" | sed -E 's#.*/issues/([0-9]+)/comments#\1#')"
    python3 -c 'import json,os,sys; p=sys.argv[1]; print(json.dumps([json.loads(l) for l in open(p)] if os.path.exists(p) else []))' "$st/comments.$n"
    exit 0 ;;
  api*) echo 0; exit 0 ;;
esac
echo "stub gh: unhandled $*" >&2; exit 1
"""

# Stub claude -p: records the prompt, then acts out $FAKE_CLAUDE_MODE.
FAKE_CLAUDE = r"""#!/usr/bin/env bash
printf '%s' "$2" > "$FAKE_STATE/prompt"
n="$(printf '%s' "$2" | sed -E 's/^\/implement #([0-9]+).*/\1/;q')"
case "$FAKE_CLAUDE_MODE" in
  limit-exit1) echo "Claude usage limit reached"; exit 1 ;;
  limit-exit0) echo "Claude usage limit reached"; exit 0 ;;
  nocommit)    echo "nothing to do"; exit 0 ;;
  pass)
    printf 'Class alignment\nOpened: x yes\n' | "$GH_BIN" issue comment "$n" --body-file -
    echo "work" > "work-$n.txt"; git add "work-$n.txt"; git commit -qm "Work for #$n"
    python3 scripts/journal.py add --type decision --stage 4 --title "Class alignment #$n" \
      --decision d --reason r >/dev/null
    git add _internal/docs/project-journal.md; git commit -qm "Journal #$n" -m "Closes #$n"; exit 0 ;;
esac
"""


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def sandbox(tmp_path):
    """A minimal repo holding the driver, cloned from a bare remote, plus stub binaries."""
    seed = tmp_path / "seed"
    (seed / "scripts").mkdir(parents=True)
    (seed / "tests").mkdir()
    (seed / "_internal" / "docs").mkdir(parents=True)
    for name in ("run-tickets.sh", "alignment-checks.sh", "journal.py"):
        shutil.copy2(ROOT / "scripts" / name, seed / "scripts" / name)
    (seed / "tests" / "test_ok.py").write_text("def test_ok():\n    assert True\n")
    (seed / ".gitignore").write_text(
        "_internal/docs/driver-status.md\n_internal/driver-logs/\n__pycache__/\n.pytest_cache/\n")
    git(tmp_path, "init", "-q", "-b", "main", str(seed))
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
    git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "seed")
    git(tmp_path, "clone", "-q", "--bare", str(seed), str(tmp_path / "remote.git"))
    work = tmp_path / "work"
    git(tmp_path, "clone", "-q", str(tmp_path / "remote.git"), str(work))
    git(work, "config", "user.name", "t")
    git(work, "config", "user.email", "t@t")

    bindir, state = tmp_path / "bin", tmp_path / "state"
    bindir.mkdir()
    state.mkdir()
    for name, body in (("gh", FAKE_GH), ("claude", FAKE_CLAUDE)):
        (bindir / name).write_text(body)
        (bindir / name).chmod(0o755)
    (state / "queue").write_text(f"{N}\n")
    (state / f"labels.{N}").write_text("ready-for-agent\n")
    return {"work": work, "bin": bindir, "state": state, "remote": tmp_path / "remote.git"}


def drive(sb, mode):
    env = {**os.environ, "FAKE_STATE": str(sb["state"]), "GH_BIN": str(sb["bin"] / "gh"),
           "CLAUDE_BIN": str(sb["bin"] / "claude"), "FAKE_CLAUDE_MODE": mode,
           "ALIGN_REGISTER": "/nonexistent"}
    return subprocess.run(["bash", "scripts/run-tickets.sh", "--next"], cwd=sb["work"], env=env,
                          capture_output=True, text=True, timeout=120)


def labels(sb):
    return (sb["state"] / f"labels.{N}").read_text().split()


def branches(sb):
    return git(sb["work"], "branch", "--format=%(refname:short)").split()


def test_pass_pushes_and_closes(sandbox):
    r = drive(sandbox, "pass")
    assert r.returncode == 0, r.stderr
    assert (sandbox["state"] / f"closed.{N}").exists()
    assert git(sandbox["work"], "rev-parse", "HEAD") == git(sandbox["remote"], "rev-parse", "main")


def test_limit_with_nonzero_exit_parks_as_interrupted(sandbox):
    r = drive(sandbox, "limit-exit1")
    assert r.returncode == 30
    assert f"interrupted/{N}" in branches(sandbox)
    assert labels(sandbox) == ["ready-for-agent"]


def test_limit_with_zero_exit_and_no_commit_parks_as_interrupted(sandbox):
    r = drive(sandbox, "limit-exit0")
    assert r.returncode == 30, r.stdout + r.stderr
    assert f"interrupted/{N}" in branches(sandbox)
    assert f"failed/{N}" not in branches(sandbox)
    assert labels(sandbox) == ["ready-for-agent"]


def test_no_commit_without_limit_text_still_fails(sandbox):
    r = drive(sandbox, "nocommit")
    assert r.returncode == 10
    assert "ready-for-human" in labels(sandbox)


def test_rerun_prompt_points_at_interrupted_branch(sandbox):
    git(sandbox["work"], "branch", f"interrupted/{N}")
    drive(sandbox, "nocommit")
    prompt = (sandbox["state"] / "prompt").read_text()
    assert prompt.startswith(f"/implement #{N}")
    assert f"interrupted/{N}" in prompt


def test_fresh_prompt_has_no_interrupted_note(sandbox):
    drive(sandbox, "nocommit")
    assert (sandbox["state"] / "prompt").read_text() == f"/implement #{N}"

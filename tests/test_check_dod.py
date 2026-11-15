from pathlib import Path
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]


def run_script(*args):
    return subprocess.run([sys.executable, "scripts/check_dod.py", "--no-compose", *args],
                          cwd=REPO, capture_output=True, text=True, timeout=60)


def overrides(failing=None):
    args = []
    for number in range(1, 11):
        args += ["--override", f"{number}={'false' if number == failing else 'true'}"]
    return args


def test_failing_check_6_reports_fail_and_exits_nonzero():
    result = run_script(*overrides(failing=6))
    assert result.returncode != 0
    assert "FAIL 6. risk oracle" in result.stdout
    lines = result.stdout.splitlines()
    assert sum(line.startswith("PASS ") for line in lines) == 9
    assert sum(line.startswith("FAIL ") for line in lines) == 1
    assert "Commit: " in result.stdout


def test_all_overrides_passing_exits_zero():
    result = run_script(*overrides())
    assert result.returncode == 0
    assert sum(line.startswith("PASS ") for line in result.stdout.splitlines()) == 10


def test_shell_wrapper_is_a_one_line_exec():
    lines = (REPO / "scripts/check_dod.sh").read_text().splitlines()
    assert lines[-1] == 'exec python3 scripts/check_dod.py "$@"'
    assert [line for line in lines if line and not line.startswith("#")] == [lines[-1]]

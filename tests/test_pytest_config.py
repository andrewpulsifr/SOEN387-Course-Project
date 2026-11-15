"""The DoD markers are registered and strict (ticket #3).

`scripts/check_dod.sh` (#20) runs `python3 -m pytest -m dodN`, so each marker
must exist and a typo must fail instead of silently selecting nothing.
"""

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def run_pytest(*args, cwd=REPO):
    return subprocess.run(
        [sys.executable, "-m", "pytest", *args],
        cwd=cwd, capture_output=True, text=True, timeout=120,
    )


def test_dod8_selects_the_no_stack_trace_test():
    result = run_pytest("--collect-only", "-q", "-m", "dod8", "tests/test_app_skeleton.py")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "test_unhandled_exception_is_500_internal_error_without_stack_trace" in result.stdout
    assert "test_valid_json_post_still_reaches_the_route" not in result.stdout


def test_all_ten_dod_markers_are_registered():
    result = run_pytest("--markers")
    for n in range(1, 11):
        assert f"@pytest.mark.dod{n}:" in result.stdout


def test_unregistered_marker_is_an_error(tmp_path):
    test_file = tmp_path / "test_typo.py"
    test_file.write_text(
        "import pytest\n\n@pytest.mark.dod11\ndef test_x():\n    pass\n",
        encoding="utf-8",
    )
    result = run_pytest("-c", str(REPO / "pytest.ini"), "--rootdir", str(tmp_path),
                        "-p", "no:cacheprovider", str(test_file), cwd=tmp_path)
    assert result.returncode != 0
    assert "'dod11' not found in `markers`" in result.stdout + result.stderr

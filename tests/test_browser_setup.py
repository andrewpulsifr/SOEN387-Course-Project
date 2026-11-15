"""The browser-test setup is reproducible and fails loudly (ticket #22).

Course: Ch. 5 §5.5 tests at the public boundary; that boundary is only proof
while the browser really runs. So the installed stack must be the pinned one,
and a run without Chromium must fail, never skip.
"""

import importlib.metadata
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_installed_browser_stack_matches_the_pins():
    pins = dict(re.findall(r"^([\w-]+)==(\S+)$",
                           (REPO / "requirements-test.txt").read_text(encoding="utf-8"),
                           re.MULTILINE))
    assert {"pytest-playwright", "playwright", "greenlet"} <= set(pins)
    for package, version in pins.items():
        assert importlib.metadata.version(package) == version, package


def test_missing_chromium_fails_the_browser_run_instead_of_skipping(tmp_path):
    env = {**os.environ, "PLAYWRIGHT_BROWSERS_PATH": str(tmp_path)}  # empty directory
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-m", "browser", "--browser", "chromium",
         "-q", "-rs", "-p", "no:cacheprovider", "tests/test_browser_swagger.py"],
        cwd=REPO, env=env, capture_output=True, text=True, timeout=120,
    )
    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    assert "Executable doesn't exist" in output
    assert "skipped" not in output and "passed" not in output

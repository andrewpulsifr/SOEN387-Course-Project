"""Definition-of-done gate: python3 scripts/check_dod.py (Docker must be running).

Starts from a clean Compose state, runs the ten stage-plan section 4 checks
through existing pytest markers and harnesses (no new test logic), prints PASS
or FAIL for each, and exits non-zero if any fails. Ends with the stack up.

Override a check's command (used by tests, never touches Compose):
    python3 scripts/check_dod.py --no-compose --override 6=false --override 1="true"
"""

from pathlib import Path
import argparse
import shlex
import shutil
import subprocess
import sys
import time
import urllib.request

REPO = Path(__file__).resolve().parents[1]
PYTEST = "python3 -m pytest -q"

CHECKS = {
    1: ("protected race cases", [f"{PYTEST} -m dod1"]),
    2: ("unsafe oversell", [f"{PYTEST} -m dod2"]),
    3: ("idempotent replay and key reuse", [f"{PYTEST} -m dod3"]),
    4: ("401, 403 and 404 cases", [f"{PYTEST} -m dod4"]),
    5: ("live conformance", [f"{PYTEST} -m dod5", "python3 tests/run_conformance.py"]),
    6: ("risk oracle", [f"{PYTEST} -m dod6"]),
    7: ("migrations from clean, restart durability",
        [f"{PYTEST} -m dod7", "python3 scripts/run_restart.py"]),
    8: ("debug off and no stack trace", [f"{PYTEST} -m dod8"]),
    9: ("layering test and self-test", [f"{PYTEST} -m dod9"]),
    10: ("clean Compose start", [f"{PYTEST} -m dod10"]),
}


def run(cmd, **kwargs):
    return subprocess.run(shlex.split(cmd), cwd=REPO, **kwargs)


def prepare_compose(timeout=180):
    """Clean state, bring the stack up, wait for /health/ready."""
    env, example = REPO / ".env", REPO / ".env.example"
    if not env.exists():
        shutil.copyfile(example, env)
    run("docker compose down -v", check=True)
    run("docker compose up -d --build --wait", check=True)
    wait_ready(timeout)


def wait_ready(timeout=180):
    """Poll the published API's /health/ready until it returns 200."""
    port = run("docker compose port api 8000", check=True, capture_output=True,
               text=True).stdout.strip()
    url = f"http://{port}/health/ready"
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as response:
                if response.status == 200:
                    return
        except OSError:
            pass
        time.sleep(2)
    raise RuntimeError(f"{url} not ready after {timeout}s")


def parse_overrides(items):
    overrides = {}
    for item in items:
        number, sep, command = item.partition("=")
        if not sep or not number.isdigit() or int(number) not in CHECKS or not command:
            raise SystemExit(f"bad --override {item!r}: use N=command with N in 1..10")
        overrides[int(number)] = [command]
    return overrides


def commit_sha():
    result = run("git rev-parse --short HEAD", capture_output=True, text=True)
    return result.stdout.strip() or "unknown"


def run_checks(overrides):
    results = {}
    for number, (name, commands) in CHECKS.items():
        passed = True
        for command in overrides.get(number, commands):
            print(f"[{number}] $ {command}", flush=True)
            if run(command).returncode != 0:
                passed = False
                break
        results[number] = passed
        print(f"{'PASS' if passed else 'FAIL'} {number}. {name}", flush=True)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--override", action="append", default=[], metavar="N=CMD",
                        help="run CMD instead of the default commands for check N")
    parser.add_argument("--no-compose", action="store_true",
                        help="skip the clean Compose start (for tests of this script)")
    args = parser.parse_args(argv)
    overrides = parse_overrides(args.override)

    sha = commit_sha()
    if not args.no_compose:
        try:
            prepare_compose()
        except (subprocess.CalledProcessError, RuntimeError) as error:
            print(f"FAIL setup: {error}")
            return 1
    results = run_checks(overrides)
    if not args.no_compose:
        try:
            wait_ready(timeout=60)
        except (subprocess.CalledProcessError, RuntimeError) as error:
            print(f"FAIL stack not healthy after checks: {error}")
            results[10] = False

    print("\nSummary")
    for number, (name, _) in CHECKS.items():
        print(f"  {'PASS' if results[number] else 'FAIL'}  {number:>2}  {name}")
    print(f"Commit: {sha}")
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())

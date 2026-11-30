"""Rehearse red/green in a temporary source copy, never patch the checkout."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
FOCUSED = ["tests/test_defense_service.py", "tests/test_app_skeleton.py",
           "tests/test_contract.py", "tests/test_readiness.py"]
CHANGES = {
    "contracts/clearfolio-openapi.yaml": (
        "                  status: { const: live }\n",
        "                  status: { const: live }\n                  service: { const: clearfolio }\n"),
    "clearfolio/routes/health.py": (
        'return jsonify({"status": "live"}), 200',
        'return jsonify({"status": "live", "service": "clearfolio"}), 200'),
}


def fingerprints():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in CHANGES}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=Path)
    args = parser.parse_args()
    target = args.run_dir.resolve()
    if target.is_relative_to(ROOT):
        raise ValueError("Defense rehearsal must be outside checkout")
    target.mkdir(parents=True, exist_ok=False)
    before = fingerprints()
    for name in ("clearfolio", "contracts", "tests", "frontend"):
        shutil.copytree(ROOT / name, target / name, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("pytest.ini", "service_logging.py"):
        shutil.copyfile(ROOT / name, target / name)
    shutil.copyfile(HERE / "defense_test.py", target / "tests/test_defense_service.py")
    started = time.monotonic()

    def run(name, paths):
        result = subprocess.run([sys.executable, "-m", "pytest", *paths, "-q"], cwd=target,
                                capture_output=True, text=True, timeout=120)
        (target / (name + ".log")).write_text(result.stdout + result.stderr)
        print(name + ":\n" + result.stdout, flush=True)
        return result

    red = run("red", [FOCUSED[0]])
    if red.returncode != 1 or "1 failed" not in red.stdout or "1 error" in red.stdout:
        raise AssertionError("Expected exactly one behavioral failure before the live change")
    for name, (old, new) in CHANGES.items():
        path = target / name
        text = path.read_text()
        if text.count(old) != 1:
            raise AssertionError("Source changed; revisit prepared edit: " + name)
        path.write_text(text.replace(old, new))
    green = run("green", FOCUSED)
    if green.returncode or "skipped" in green.stdout:
        raise AssertionError("Focused check must pass without skips")
    if fingerprints() != before:
        raise AssertionError("Checkout changed during isolated defense verification")
    summary = {"redExit": red.returncode, "greenExit": green.returncode,
               "elapsedSeconds": round(time.monotonic() - started, 3),
               "checkoutFingerprints": before, "checkoutUnchanged": True,
               "focusedCommand": "python3 -m pytest " + " ".join(FOCUSED) + " -q"}
    (target / "defense-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("PASS: red/green verified only in external copy; checkout change left for defense")


if __name__ == "__main__":
    main()

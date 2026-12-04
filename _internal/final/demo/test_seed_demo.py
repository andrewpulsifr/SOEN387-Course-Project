"""Live seed verification on a disposable demo project and loopback ports."""

import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
from urllib.request import urlopen
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[3]
SEED = Path(__file__).with_name("seed_demo.py")


def free_ports():
    with socket.socket() as api, socket.socket() as db, socket.socket() as operator:
        sockets = (api, db, operator)
        for sock in sockets:
            sock.bind(("127.0.0.1", 0))
        return [str(sock.getsockname()[1]) for sock in sockets]


def test_seed_states_and_reject_populated_demo():
    assert SEED.is_file(), "Missing presenter seed command"
    project = f"clearfolio-demo-seed-test-{uuid4().hex[:8]}"
    api_port, db_port, operator_port = free_ports()
    passcodes = {f"g{group}-{role}": secrets.token_urlsafe(24)
                 for group in (1, 2) for role in ("member", "approver1", "approver2", "outsider")}
    env = {**os.environ, "CLEARFOLIO_DEMO_PASSCODES": json.dumps(passcodes),
           "CLEARFOLIO_DEMO_PROJECT": project, "CLEARFOLIO_OPERATOR_PORT": operator_port,
           "CLEARFOLIO_DEMO_TOKEN_SECRET": "cleanup", "CLEARFOLIO_DEMO_LAUNCH_ID": "cleanup"}

    def run(*command, check=True):
        return subprocess.run(command, cwd=ROOT, env=env, check=check, text=True,
                              capture_output=True, timeout=240)

    launcher = (sys.executable, "scripts/demo.py", "--project", project)
    seed = (sys.executable, str(SEED), "--project", project,
            "--api-port", api_port, "--operator-port", operator_port)
    operator = f"http://127.0.0.1:{operator_port}"
    try:
        run(*launcher, "--prepare")
        run(*launcher, "--fresh", "--no-open", "--api-port", api_port, "--db-port", db_port)
        result = run(*seed, check=False)
        assert result.returncode == 0, result.stderr
        for label in ("Unreviewed draft", "Changes requested (revision 2)", "Approved draft",
                      "READY analysis", "FAILED analysis", "Committed with receipt", "Dead letter"):
            assert label in result.stdout
        assert result.stdout.count(f"http://127.0.0.1:{api_port}/workspace/groups/1/proposals/") == 7

        def operator_rows():
            with urlopen(operator + "/api/scenarios", timeout=5) as response:
                return json.load(response)["scenarios"]

        rows = operator_rows()
        assert len(rows) == 6
        dead, = (row for row in rows if row["needsReview"])
        with sync_playwright() as playwright:
            with playwright.chromium.launch() as browser:
                page = browser.new_page()
                page.goto(operator)
                expect(page.get_by_role("button", name=f"Scenario #{dead['scenarioId']}", exact=False)
                       .get_by_text("Needs review")).to_be_visible()
        repeated = run(*seed, check=False)
        assert repeated.returncode != 0
        assert "not fresh" in repeated.stderr
        assert (f"python3 scripts/demo.py --fresh --project {project} "
                f"--api-port {api_port} --db-port {db_port}") in repeated.stderr
        assert operator_rows() == rows
    finally:
        run("docker", "compose", "--env-file", "/dev/null", "-p", f"{project}-operator",
            "-f", "_internal/operator_browser/compose.yaml", "down", check=False)
        run("docker", "compose", "-p", project, "-f", "compose.demo.yaml", "down", "-v",
            check=False)

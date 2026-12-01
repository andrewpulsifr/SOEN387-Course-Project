"""Disposable Compose/Chromium evidence for #51; run from the repository root."""

import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "tests"), str(REPO)]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return str(sock.getsockname()[1])


def main():
    env = dict(os.environ)
    # Only example development values; never read or modify .env.
    env.update(line.split("=", 1) for line in (REPO / ".env.example").read_text().splitlines()
               if line and not line.startswith("#"))
    env.update(API_PORT=free_port(), DB_PORT=free_port(),
               CLEARFOLIO_PRICE_FIXTURE="prices-demo-v2", PRICE_PROVIDER_FIXTURE="prices-demo-v2",
               CLEARFOLIO_DEMO_SESSION_SECRET=secrets.token_urlsafe(48),
               CLEARFOLIO_DEMO_PASSCODES=json.dumps({
                   f"g{g}-{suffix}": secrets.token_urlsafe(24)
                   for g in (1, 2) for suffix in ("member", "approver1", "approver2", "outsider")}))
    os.environ.update(env)
    with tempfile.TemporaryDirectory(prefix="clearfolio-ticket51-") as work:
        override = Path(work) / "compose.yaml"
        override.write_text("""services:
  api:
    environment:
      CLEARFOLIO_DEMO_MODE: '1'
      CLEARFOLIO_DEMO_SESSION_SECRET: '${CLEARFOLIO_DEMO_SESSION_SECRET}'
      CLEARFOLIO_DEMO_PASSCODES: '${CLEARFOLIO_DEMO_PASSCODES}'
""")
        compose = ["docker", "compose", "--env-file", ".env.example", "-p", "clearfolio-ticket51",
                   "-f", "compose.yaml", "-f", str(override)]

        def run(*args, **kwargs):
            return subprocess.run([*compose, *args], env=env, cwd=REPO, check=True, **kwargs)

        try:
            run("up", "-d", "--build", "--wait")
            origin = "http://127.0.0.1:" + env["API_PORT"]
            database = "postgresql://clearfolio:clearfolio@127.0.0.1:" + env["DB_PORT"] + "/clearfolio"
            from playwright.sync_api import sync_playwright
            from test_browser_portfolio_history import (
                test_apply_refreshes_snapshot_and_chart_together,
                test_portfolio_inspection_controls_and_narrow_layout,
                test_zero_value_history_keeps_snapshot_visible_and_recovers,
            )
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                page = browser.new_page()
                screenshots = Path(tempfile.gettempdir()) / "ticket51-screenshots"
                screenshots.mkdir(exist_ok=True)
                test_portfolio_inspection_controls_and_narrow_layout(
                    page, origin, database, screenshots)
                test_apply_refreshes_snapshot_and_chart_together(page, origin, database)
                test_zero_value_history_keeps_snapshot_visible_and_recovers(page, origin, database)
                browser.close()
            # One Apply scenario charged once; repeated history reads did not charge.
            script = """import json, os, urllib.request
request = urllib.request.Request('http://127.0.0.1:8001/holds/scenario-1',
    headers={'X-Inspection-Key': os.environ['PRICE_PROVIDER_INSPECTION_KEY']})
with urllib.request.urlopen(request) as response:
    body = json.load(response)
    assert body['chargeCount'] == 1 and body['status'] == 'CAPTURED', body
print('PROVIDER PASS: exactly one capture for the scenario; history reads are local')
"""
            run("exec", "-T", "price-provider", "python3", "-c", script)
            subprocess.run([sys.executable, "tests/run_conformance.py"], env={
                **env, "CLEARFOLIO_TEST_DATABASE_URL": database}, cwd=REPO, check=True)
            print("LIVE PASS: Portfolio controls, narrow layout, cash-inclusive values, "
                  "provider-backed Apply and coherent chart refresh; saved paired evidence retained; "
                  "zero-value snapshot access and recovery",
                  flush=True)
        finally:
            run("down", "-v", "--remove-orphans")


if __name__ == "__main__":
    main()

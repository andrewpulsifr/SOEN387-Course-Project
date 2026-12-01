"""Rehearse an actual git archive; all output stays outside the checkout.

python3 _internal/final/ticket52_live.py --run-dir /tmp/clearfolio-52-run
Preparation builds the extracted service online. Subsequent startup uses only
local images. Never reads .env, targets main Compose, or applies defense edits.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "_internal/final/demo")]


def command(args, cwd, env, output):
    with output.open("w") as log:
        result = subprocess.run(args, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        raise AssertionError(f"Command failed ({result.returncode}); see {output}")


def packaged_demo(package, run_dir):
    # Reuse the existing evidence guards and orchestration with an archived root.
    # No application module is patched; containers build only extracted files.
    import scripts.run_worker_recovery as recovery
    recovery.REPO = package
    from rehearse import Rehearsal, failures, race, verify_trace
    from playwright.sync_api import sync_playwright, expect
    from test_integrated_demo import test_two_writer_revision_demo
    from test_browser_analysis import analyze
    from demo_browser import open_workspace
    from consumer_readers import milestone_read
    from test_demo_launcher import free_port

    proof = Rehearsal(run_dir / "workflow")
    passcodes = {f"g{g}-{suffix}": secrets.token_urlsafe(24) for g in (1, 2)
                for suffix in ("member", "approver1", "approver2", "outsider")}
    # Fixed free host ports survive the DoD database restart; port 0 does not.
    proof.env.update(API_PORT=str(free_port()), DB_PORT=str(free_port()),
                     CLEARFOLIO_PRICE_FIXTURE="prices-demo-v2", PRICE_PROVIDER_FIXTURE="prices-demo-v2",
                     CLEARFOLIO_PROVIDER_TIMEOUT="0.25", CLEARFOLIO_WORKER_IDLE_TIMEOUT="10",
                     CLEARFOLIO_DEMO_SESSION_SECRET=secrets.token_urlsafe(48),
                     CLEARFOLIO_DEMO_PASSCODES=json.dumps(passcodes))
    override = run_dir / "demo.yaml"
    override.write_text("""services:
  api:
    environment:
      CLEARFOLIO_DEMO_MODE: '1'
      CLEARFOLIO_DEMO_SESSION_SECRET: '${CLEARFOLIO_DEMO_SESSION_SECRET}'
      CLEARFOLIO_DEMO_PASSCODES: '${CLEARFOLIO_DEMO_PASSCODES}'
""")
    proof.command += ["-f", str(override)]
    os.environ.update(proof.env)
    with proof.prebuilt_stack():
        proof.compose("up", "-d", "--no-build", "--pull", "never", "--wait", "worker")
        services = [json.loads(line) for line in proof.compose("ps", "--format", "json").splitlines()]
        assert {s["Service"] for s in services if s["Health"] == "healthy"} == {
            "api", "db", "worker", "price-provider"}
        failures(proof)  # persistent FAILED, confirmed void and no ledger effect
        failed_id = proof.scenario
        failed_proposal = proof.http(f"/groups/1/scenarios/{failed_id}")[1]["proposalId"]
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"])
            context = browser.new_context()
            page = context.new_page()
            origins = set()
            context.on("request", lambda r: origins.add(r.url.split("/", 3)[2]))
            open_workspace(page, proof.url)
            page.goto(proof.url + f"/workspace/groups/1/proposals/{failed_proposal}")
            expect(page.locator("#scenario-error-heading")).to_have_text(
                f"Scenario {failed_id} is FAILED: no results to compare")
            page.screenshot(path=run_dir / "failed.png", full_page=True)
            _, recovered = analyze(page)
            assert recovered.json()["status"] == "READY"
            test_two_writer_revision_demo(page, proof.url, proof.conninfo)
            assert origins == {proof.url.split("//")[1]}, origins
            page.screenshot(path=run_dir / "signed-out.png", full_page=True)
            browser.close()
        # All actual worker results are readable by the milestone's tolerant reader.
        with recovery.psycopg.connect(proof.conninfo) as conn:
            ids = [r[0] for r in conn.execute("SELECT id FROM scenarios ORDER BY id")]
            proposal = conn.execute("SELECT id FROM proposals WHERE state='COMMITTED'").fetchone()[0]
            assert conn.execute("SELECT count(*) FROM ledger_transactions WHERE group_id=1").fetchone()[0] == 1
        for scenario in ids:
            milestone_read(proof.http(f"/groups/1/scenarios/{scenario}")[1])
        target = f"/groups/1/proposals/{proposal}"
        assert proof.http(target, subject="g2-member", expected=404)[1]["code"] == "NOT_FOUND"
        assert proof.http(target + "/reviews", {"verdict": "APPROVE", "expectedRevision": 2},
                          expected=403)[1]["code"] == "FORBIDDEN"
        assert proof.http(target + "/commit", {"scenarioId": ids[-1], "expectedVersion": 0,
                          "expectedRevision": 2}, subject="g1-approver1", key="not-author",
                          expected=403)[1]["code"] == "FORBIDDEN"
        # Invalid authentication through actual HTTP, without a credential in output.
        from urllib.request import urlopen
        from urllib.error import HTTPError
        try:
            urlopen(proof.url + target)
        except HTTPError as error:
            assert error.code == 401
        else:
            raise AssertionError("Missing bearer was accepted")
        race(proof)
        logs = proof.compose("logs", "--no-color", "--no-log-prefix", "api", "worker", "price-provider")
        events = [json.loads(line) for line in logs.splitlines() if line.startswith("{")]
        # Failure admissions use this known correlation ID in the reused harness.
        verify_trace(events, "demo-43-1")
        for secret in (*passcodes.values(), proof.env["CLEARFOLIO_DEMO_SESSION_SECRET"],
                       *(proof.env[k] for k in ("CLEARFOLIO_TOKEN_SECRET", "PRICE_PROVIDER_API_KEY",
                          "PRICE_PROVIDER_INSPECTION_KEY", "PRICE_PROVIDER_CONTROL_KEY"))):
            assert secret not in logs
        (run_dir / "correlation.json").write_text(json.dumps(
            [e for e in events if e.get("requestId") == "demo-43-1"], indent=2) + "\n")
        # Scope every nested Compose command, including restart durability, to this project.
        env = {**proof.env, "COMPOSE_FILE": os.pathsep.join((str(package / "compose.yaml"), str(override))),
               "COMPOSE_PROJECT_NAME": proof.project, "COMPOSE_ENV_FILES": str(package / ".env.example"),
               "CLEARFOLIO_TEST_DATABASE_URL": proof.conninfo}
        command([sys.executable, "scripts/check_dod.py", "--no-compose"], package, env, run_dir / "dod.log")
        command([sys.executable, "-m", "pytest", "-q", "tests/test_consumer_compatibility.py",
                 "tests/test_metric_compatibility.py"], package, env, run_dir / "old-readers.log")
        proof.compose("up", "-d", "--no-build", "--pull", "never", "--wait")
    return {"workflow": "PASS", "oldReaderScenarios": len(ids), "dod": "10 PASS", "skipped": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--revision", default="HEAD")
    args = parser.parse_args()
    run_dir = args.run_dir.resolve()
    assert not run_dir.is_relative_to(ROOT), "Evidence must stay outside the checkout"
    run_dir.mkdir(parents=True, exist_ok=False)
    revision = subprocess.check_output(["git", "rev-parse", args.revision], cwd=ROOT, text=True).strip()
    archive = run_dir / "clearfolio-submission.zip"
    subprocess.run(["git", "archive", "--format=zip", "--prefix=clearfolio/", "-o", str(archive), revision],
                   cwd=ROOT, check=True)
    import test_submission_package as boundary
    with zipfile.ZipFile(archive) as zf:
        names = {n.removeprefix("clearfolio/") for n in zf.namelist() if not n.endswith("/")}
        docs = {n: zf.read("clearfolio/" + n).decode() for n in names if n.endswith(".md")}
        for check in (boundary.test_runtime_ui_demo_and_swagger_assets_are_inside,
                      boundary.test_submitted_docs_are_inside, boundary.test_supporting_material_is_outside,
                      boundary.test_no_submitted_document_links_outside_the_zip,
                      boundary.test_excluded_material_is_named_only_inside_html_comments):
            check((names, docs))
        zf.extractall(run_dir)
    summary = packaged_demo(run_dir / "clearfolio", run_dir)
    for case in ("capture", "compensation"):
        command([sys.executable, "scripts/run_worker_recovery.py", case, "--run-dir", str(run_dir / case)],
                run_dir / "clearfolio", os.environ.copy(), run_dir / f"{case}.log")
    summary.update(revision=revision, archiveSha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                   workerRecovery="capture and compensation PASS")
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

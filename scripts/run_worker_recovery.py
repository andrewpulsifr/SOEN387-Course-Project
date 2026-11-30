"""Worker-only crash proof in an isolated Compose project; never run by pytest.

Uses only .env.example development values. Raw output stays in --run-dir,
which must be outside this checkout. No existing project is stopped or removed.
"""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from clearfolio.auth import TokenAuth


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def verify_capture(before, after, pre_provider, post_provider):
    """Fail closed unless the interrupted result is exactly the published result."""
    require(before["status"] == "RUNNING" and before["results"] is None
            and before["job_status"] == "pending", "Worker finished before the crash")
    require(before["capture_intent"] is not None, "No committed capture intent")
    require(after["status"] == "READY" and after["job_status"] == "done",
            "Recovery did not complete scenario and outbox")
    require(after["capture_intent"] == before["capture_intent"]
            and after["results"] == before["capture_intent"]["result"],
            "Recovery changed the saved result")
    require(before["result_count"] == 0 and after["result_count"] == 1
            and after["scenario_count"] == after["job_count"] == 1,
            "Expected exactly one scenario, result and outbox entry")
    require(pre_provider == post_provider and post_provider["status"] == "CAPTURED"
            and post_provider["chargeCount"] == 1
            and post_provider["captureOutcome"]["status"] == "CAPTURED",
            "Provider lost capture evidence or charged more than once")


def verify_compensation(before, after, pre_provider, post_provider, calls):
    """The committed phase routes reclaim to void even with processing budget left."""
    require(before["status"] == "RUNNING" and before["job_status"] == "pending"
            and before["phase"] == "compensating"
            and before["attempts"] == before["void_attempts"] == 1
            and before["original_reason"] == "INVALID_PROVIDER_DATA",
            "Missing committed compensation reason and first unconfirmed void")
    require(after["status"] == "FAILED" and after["job_status"] == "done"
            and after["phase"] == before["phase"]
            and after["original_reason"] == before["original_reason"]
            and after["attempts"] == 1 and after["void_attempts"] == 3,
            "Recovery reset a budget, resumed processing or changed the original reason")
    require(before["capture_intent"] is after["capture_intent"] is None
            and before["results"] is after["results"] is None,
            "Malformed snapshot unexpectedly published a result or capture intent")
    require(after["failure"] == {"code": "PRICE_DATA_INVALID",
            "message": "Prices could not be validated.", "recommendedAction": "NONE"},
            "Public failure lost the original processing reason")
    require(pre_provider == post_provider and post_provider["status"] == "VOIDED"
            and post_provider["chargeCount"] == 0 and post_provider["captureOutcome"] is None,
            "Provider changed process or captured instead of voiding")
    require([(c["operation"], c["status"]) for c in calls] == [("voids", 503), ("voids", 200)],
            "Replacement did not make only the same-key void (keyed 503 then confirmation)")


def wait_for(read, predicate, description, timeout=40):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = read()
        if predicate(value):
            return value
        time.sleep(0.1)
    raise AssertionError(f"Timed out waiting for {description}; last observation: {value}")


class ComposeProof:
    def __init__(self, run_dir):
        self.run_dir = run_dir.resolve()
        require(not self.run_dir.is_relative_to(REPO), "Raw logs must be outside the repo")
        self.run_dir.mkdir(parents=True, exist_ok=False)
        self.project = "cf-recovery-" + uuid4().hex[:12]
        values = dict(line.split("=", 1) for line in (REPO / ".env.example").read_text().splitlines()
                      if line and not line.startswith("#"))
        # Override inherited service settings too: never use local .env or credentials.
        values.update(API_PORT="0", DB_PORT="0", PRICE_PROVIDER_CONTROL_ENABLED="1",
                      CLEARFOLIO_PROVIDER_TIMEOUT="10", CLEARFOLIO_WORKER_IDLE_TIMEOUT="40")
        self.env = {**os.environ, **values}
        self.auth = TokenAuth(values["CLEARFOLIO_TOKEN_SECRET"], values["CLEARFOLIO_TOKEN_ISSUER"],
                              values["CLEARFOLIO_TOKEN_AUDIENCE"])
        self.command = ["docker", "compose", "--project-name", self.project,
                        "--env-file", str(REPO / ".env.example"), "-f", str(REPO / "compose.yaml")]
        self.started = time.monotonic()

    def compose(self, *args, timeout=120):
        result = subprocess.run([*self.command, *args], cwd=REPO, env=self.env,
                                capture_output=True, text=True, timeout=timeout)
        with (self.run_dir / "compose.log").open("a") as log:
            log.write(json.dumps(list(args)) + "\n" + result.stdout + result.stderr)
        require(result.returncode == 0, f"Compose {args[0]} failed; see {self.run_dir}/compose.log")
        return result.stdout.strip()

    @contextmanager
    def stack(self):
        try:
            self.compose("up", "-d", "--build", "--wait", "--wait-timeout", "90",
                         "db", "api", "price-provider", timeout=240)
            self.url = "http://" + self.compose("port", "api", "8000")
            db_address = self.compose("port", "db", "5432")
            self.conninfo = "postgresql://clearfolio:clearfolio@" + db_address + "/clearfolio"
            yield self
        finally:
            try:
                logs = self.compose("logs", "--no-color", "--no-log-prefix")
                (self.run_dir / "services.log").write_text(logs + "\n")
            finally:
                # Keep volumes, including this disposable project's volume. Never use -v.
                self.compose("down", "--timeout", "3")

    def api(self, path, body=None, expected=200):
        headers = {"Authorization": "Bearer " + self.auth.mint("g1-member")}
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = Request(self.url + path, headers=headers,
                          data=json.dumps(body).encode() if body is not None else None)
        try:
            response = urlopen(request, timeout=12)
        except HTTPError as error:
            response = error
        with response:
            value = json.load(response)
            require(response.status == expected, f"API {path}: {response.status} {value}")
            return value

    def admit(self):
        proposal = self.api("/groups/1/proposals", {"side": "BUY", "securityId": "B",
                                                  "quantity": 1}, expected=201)
        accepted = self.api(f"/groups/1/proposals/{proposal['proposalId']}/scenarios", {}, expected=202)
        self.scenario = accepted["scenarioId"]
        self.status_url = accepted["statusUrl"]

    def provider(self, path, body=None):
        # Run on the private network with credentials already inside the provider.
        # Keys never enter command arguments, logs or the API container environment.
        code = """import json, os, sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError
path, body = json.loads(sys.argv[1])
header, setting = ('X-Inspection-Key', 'PRICE_PROVIDER_INSPECTION_KEY') if body is None else ('X-Control-Key', 'PRICE_PROVIDER_CONTROL_KEY')
headers = {header: os.environ[setting], 'Content-Type': 'application/json'}
req = Request('http://127.0.0.1:8001' + path, headers=headers, data=json.dumps(body).encode() if body is not None else None)
try:
    response = urlopen(req, timeout=3)
except HTTPError as error:
    response = error
with response:
    print(json.dumps({'status': response.status, 'body': json.load(response)}))
"""
        value = json.loads(self.compose("exec", "-T", "price-provider", "python3", "-c", code,
                                        json.dumps([path, body])))
        require(value["status"] == 200, f"Provider {path}: {value}")
        return value["body"]

    def arm(self, operation, mode, **settings):
        prefix = {"snapshot": "scenario", "capture": "capture", "void": "void"}[operation]
        return self.provider("/_control", {"operation": operation, "mode": mode,
                             "key": f"{prefix}-{self.scenario}", "times": 1, **settings})

    def hold(self):
        return self.provider(f"/holds/scenario-{self.scenario}")

    def state(self):
        with psycopg.connect(self.conninfo, row_factory=dict_row, connect_timeout=3,
                             options="-c statement_timeout=3000") as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            return conn.execute("""
                SELECT s.status, s.results, s.capture_intent, s.failure,
                       o.status AS job_status, o.phase, o.attempts, o.void_attempts, o.original_reason,
                       (SELECT count(*) FROM scenarios) AS scenario_count,
                       (SELECT count(*) FROM scenarios WHERE results IS NOT NULL) AS result_count,
                       (SELECT count(*) FROM outbox) AS job_count
                FROM scenarios s JOIN outbox o ON o.scenario_id = s.id WHERE s.id = %s
                """, (self.scenario,)).fetchone()

    def assets(self):
        with psycopg.connect(self.conninfo, connect_timeout=3) as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            return {table: [row[0] for row in conn.execute(
                    f"SELECT to_jsonb(t) FROM {table} t ORDER BY to_jsonb(t)::text")]
                    for table in ("portfolios", "holdings", "ledger_transactions")}

    def identity(self, service):
        container = self.compose("ps", "-q", service)
        value = subprocess.run(["docker", "inspect", container], capture_output=True,
                               text=True, check=True, timeout=10)
        [info] = json.loads(value.stdout)
        return {"id": info["Id"], "startedAt": info["State"]["StartedAt"],
                "restarts": info["RestartCount"], "running": info["State"]["Running"]}

    def crash(self):
        before = self.identity("worker")
        self.compose("kill", "--signal", "SIGKILL", "worker")
        return before

    def restart(self, previous_worker):
        self.compose("start", "worker")
        replacement = self.identity("worker")
        require(replacement["running"] and replacement["startedAt"] != previous_worker["startedAt"],
                "Worker process did not restart")
        return replacement

    def calls_since(self, started_at):
        logs = self.compose("logs", "--no-color", "--no-log-prefix", "--since", started_at, "worker")
        events = []
        for line in logs.splitlines():
            if line.startswith("{"):
                event = json.loads(line)
                if event.get("event") == "provider.call":
                    events.append(event)
        require(events and all(e["scenarioId"] == self.scenario for e in events),
                "Missing or unrelated replacement provider calls")
        return events

    def record(self, name, **fields):
        value = {"checkpoint": name, "elapsedSeconds": round(time.monotonic() - self.started, 3), **fields}
        if "process" in fields:
            started = datetime.fromisoformat(fields["process"]["startedAt"].replace("Z", "+00:00"))
            value["providerUptimeSeconds"] = round((datetime.now(timezone.utc) - started).total_seconds(), 3)
        with (self.run_dir / "evidence.jsonl").open("a") as log:
            log.write(json.dumps(value, sort_keys=True) + "\n")
        print(f"{name}: {value['elapsedSeconds']}s (evidence.jsonl)", flush=True)


def run_capture(proof):
    assets = proof.assets()
    proof.admit()
    provider_process = proof.identity("price-provider")
    proof.arm("capture", "delay", delay=25)
    proof.compose("up", "-d", "--no-deps", "worker")
    wait_for(proof.state, lambda s: s["capture_intent"] is not None, "committed capture intent")
    captured = wait_for(proof.hold, lambda h: h["status"] == "CAPTURED", "provider capture")
    before = proof.state()
    require(before["status"] == "RUNNING" and captured["chargeCount"] == 1,
            "Capture was not established before stopping the worker")
    proof.record("capture-before-kill", state=before, provider=captured, process=provider_process)
    old_worker = proof.crash()
    require(proof.state() == before, "Crash changed committed state")
    replacement = proof.restart(old_worker)
    after = wait_for(proof.state, lambda s: s["status"] in {"READY", "FAILED"}, "recovered result")
    recovered = proof.hold()
    verify_capture(before, after, captured, recovered)
    require(proof.api(proof.status_url) == {"scenarioId": proof.scenario, **before["capture_intent"]["result"]},
            "HTTP did not return the exact saved result")
    require([e["operation"] for e in proof.calls_since(replacement["startedAt"])] == ["captures"],
            "Recovery fetched a new snapshot or did not replay capture exactly once")
    require(proof.assets() == assets, "Analysis changed assets or ledger")
    require(proof.identity("price-provider") == provider_process, "Provider container restarted")
    proof.record("capture-PASS", state=after, provider=recovered, process=proof.identity("price-provider"),
                 workerBefore=old_worker, workerAfter=replacement, assetsUnchanged=True)


def run_compensation(proof):
    assets = proof.assets()
    proof.admit()
    provider_process = proof.identity("price-provider")
    proof.arm("snapshot", "malformed")
    proof.arm("void", "503")  # First void is unconfirmed and its count commits.
    # Keep the next reply in flight while the observer reads the committed count.
    # The provider commits VOIDED first; SIGKILL rolls back only this local attempt.
    proof.arm("void", "delay", delay=25)
    proof.compose("up", "-d", "--no-deps", "worker")
    wait_for(proof.state, lambda s: s["phase"] == "compensating" and s["void_attempts"] == 1,
             "committed compensation and unconfirmed void")
    voided = wait_for(proof.hold, lambda h: h["status"] == "VOIDED", "delayed second void")
    before = proof.state()
    require(before["status"] == "RUNNING" and before["void_attempts"] == 1,
            "Delayed void finished before the crash")
    original_calls = proof.calls_since(proof.identity("worker")["startedAt"])
    require([(e["operation"], e["status"]) for e in original_calls]
            == [("snapshots", 200), ("voids", 503)],
            "Expected malformed snapshot and first unconfirmed void before crash")
    proof.record("compensation-before-kill", state=before, provider=voided,
                 process=provider_process, calls=original_calls)
    old_worker = proof.crash()
    require(proof.state() == before, "Crash lost compensation phase, reason or counts")
    # The exact 503 then 200 sequence proves this key was consumed after restart,
    # without relying on timing or logging request headers. Both voids count.
    proof.arm("void", "503")
    replacement = proof.restart(old_worker)
    after = wait_for(proof.state, lambda s: s["status"] in {"READY", "FAILED"}, "confirmed void failure")
    recovered = proof.hold()
    calls = proof.calls_since(replacement["startedAt"])
    verify_compensation(before, after, voided, recovered, calls)
    public = proof.api(proof.status_url)
    require(public["status"] == "FAILED" and public["failure"] == after["failure"]
            and public["current"] is public["proposed"] is None and "history" not in public,
            "HTTP failed scenario lost the original reason or gained results")
    require(proof.assets() == assets, "Compensation changed assets or ledger")
    require(proof.identity("price-provider") == provider_process, "Provider container restarted")
    proof.record("compensation-PASS", state=after, provider=recovered, calls=calls,
                 process=proof.identity("price-provider"), workerBefore=old_worker,
                 workerAfter=replacement, voidKey=f"void-{proof.scenario}",
                 processingRemaining=3 - after["attempts"], voidRemaining=3 - after["void_attempts"],
                 assetsUnchanged=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["capture", "compensation"])
    parser.add_argument("--run-dir", type=Path, required=True, help="New directory outside the checkout")
    args = parser.parse_args()
    try:
        proof = ComposeProof(args.run_dir)
        with proof.stack():
            {"capture": run_capture, "compensation": run_compensation}[args.case](proof)
    except Exception as error:
        print(f"Worker recovery FAILED: {error}", file=sys.stderr, flush=True)
        return 1
    print(f"Worker recovery {args.case} PASS; project stopped; raw logs: {args.run_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

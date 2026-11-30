"""Live acceptance on an isolated, disposable four-service Compose project.

Run from the repo root: python3 _internal/final/check_ticket39.py
This restarts dependencies, so keep it outside pytest like run_restart.py.
"""

import json
import os
from pathlib import Path
import socket
import subprocess
import time
import uuid
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_for(check, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if check():
            return
        time.sleep(0.5)
    raise AssertionError("Acceptance check did not converge")


def main():
    project = "clearfolio-ticket39-" + uuid.uuid4().hex[:8]
    env = dict(os.environ)
    for line in (ROOT / ".env.example").read_text().splitlines():
        if line and not line.startswith("#"):
            key, value = line.split("=", 1)
            env[key] = value
    env.update(API_PORT=str(free_port()), DB_PORT=str(free_port()),
               PRICE_PROVIDER_CONTROL_ENABLED="1")
    command = ["docker", "compose", "--env-file", str(ROOT / ".env.example"),
               "-p", project, "-f", str(ROOT / "compose.yaml")]

    def compose(*args, check=True):
        result = subprocess.run([*command, *args], env=env, cwd=ROOT,
                                capture_output=True, text=True)
        if check and result.returncode:
            # Command output may include secrets: report only the operation.
            raise AssertionError("Compose failed: " + " ".join(args[:2]))
        return result

    def health(service):
        rows = json.loads(compose("ps", "--format", "json", service).stdout)
        return rows.get("Health")

    origin = "http://127.0.0.1:" + env["API_PORT"]

    def http(path, body=None, headers=None):
        data = None if body is None else json.dumps(body).encode()
        try:
            response = urlopen(Request(origin + path, data=data, headers={
                "Content-Type": "application/json", **(headers or {}),
            }), timeout=8)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def terminal(path):
        status, body = http(path, headers=auth)
        return status == 200 and body["status"] in {"READY", "FAILED"}

    def admit(correlation):
        status, body = http("/groups/1/proposals", {"side": "BUY", "securityId": "B", "quantity": 1}, auth)
        assert status == 201
        status, accepted = http(f"/groups/1/proposals/{body['proposalId']}/scenarios", {},
                                {**auth, "X-Request-ID": correlation})
        assert status == 202
        return accepted

    def control(mode):
        # Call internally; provider is never published to the host.
        code = ("import json,os,urllib.request; "
                "request=urllib.request.Request('http://price-provider:8001/_control', "
                "data=json.dumps({'mode': '" + mode + "', 'times': 1}).encode(), "
                "headers={'Content-Type':'application/json','X-Control-Key':os.environ['PRICE_PROVIDER_CONTROL_KEY']}); "
                "assert urllib.request.urlopen(request).status == 200")
        # The provider's own environment holds its control credential.
        compose("exec", "-T", "price-provider", "python3", "-c", code)

    try:
        compose("up", "-d", "--build", "--wait", "--wait-timeout", "90")
        assert all(health(name) == "healthy" for name in ("db", "api", "worker", "price-provider"))
        assert http("/health/live")[0] == http("/health/ready")[0] == 200
        provider = json.loads(compose("ps", "--format", "json", "price-provider").stdout)
        assert all(port["PublishedPort"] == 0 for port in provider.get("Publishers", []))
        compose("kill", "-s", "SIGSTOP", "worker")
        try:
            wait_for(lambda: health("worker") == "unhealthy", timeout=25)
        finally:
            compose("kill", "-s", "SIGCONT", "worker")
        wait_for(lambda: health("worker") == "healthy")
        compose("stop", "db")
        try:
            assert http("/health/live")[0] == 200
            assert http("/health/ready")[0] == 503
            wait_for(lambda: health("worker") == "unhealthy")
        finally:
            compose("start", "db")
        wait_for(lambda: health("worker") == "healthy" and health("api") == "healthy")
        token = compose("exec", "-T", "api", "python3", "-m", "clearfolio.auth", "g1-member").stdout.strip()
        auth = {"Authorization": "Bearer " + token}
        ready = admit("ticket39-ready")
        wait_for(lambda: terminal(ready["statusUrl"]))
        assert http(ready["statusUrl"], headers=auth)[1]["status"] == "READY"
        control("malformed")
        failed = admit("ticket39-failed")
        wait_for(lambda: terminal(failed["statusUrl"]))
        assert http(failed["statusUrl"], headers=auth)[1]["status"] == "FAILED"
        compose("stop", "price-provider")
        try:
            dead = admit("ticket39-outage")
            wait_for(lambda: terminal(dead["statusUrl"]))
            assert health("api") == health("worker") == "healthy"
            assert http("/health/live")[0] == http("/health/ready")[0] == 200
            counts = compose("exec", "-T", "db", "psql", "-U", "clearfolio", "-Atc",
                             "SELECT attempts, void_attempts, status FROM outbox WHERE scenario_id = "
                             + str(dead["scenarioId"])).stdout.strip()
            assert counts == "3|3|dead"
        finally:
            compose("start", "price-provider")
        sensitive = "private-personal-header-body-value"
        for path in ("/unknown/" + sensitive, "/groups/1/proposals"):
            status, body = http(path + "?access_token=" + sensitive, {"secret": sensitive},
                                {**auth, "X-Subject": sensitive, "X-Api-Key": env["PRICE_PROVIDER_API_KEY"]})
            assert status in {400, 404} and sensitive not in json.dumps(body)
        logs = compose("logs", "--no-log-prefix", "api", "worker", "price-provider").stdout
        for value in (token, sensitive, "g1-member", env["PRICE_PROVIDER_API_KEY"],
                      env["PRICE_PROVIDER_INSPECTION_KEY"], env["PRICE_PROVIDER_CONTROL_KEY"]):
            assert value not in logs
        assert "Traceback" not in logs and "Authorization" not in logs
        trace = []
        for line in logs.splitlines():
            if line.startswith("{"):
                event = json.loads(line)
                if event.get("requestId", "").startswith("ticket39-"):
                    trace.append(event)
        for correlation, outcome in (("ticket39-ready", "job.ready"), ("ticket39-failed", "job.failed"),
                                     ("ticket39-outage", "job.dead_letter")):
            events = [event for event in trace if event["requestId"] == correlation]
            assert {"http.request", "job.claimed", "provider.call", outcome} <= {event["event"] for event in events}
            if correlation == "ticket39-ready":
                assert any(event.get("path") == "/snapshots" for event in events)
                assert any(event.get("path") == "/captures" for event in events)
        report = {"checks": ["clean four-service startup", "internal provider", "stale heartbeat",
                              "database loss/recovery", "correlated ready/failed/dead-letter",
                              "provider outage: 3 processing + 3 void attempts; API/worker healthy",
                              "sensitive values absent from live logs/errors"], "trace": trace}
        (ROOT / "_internal/final/ticket-39-live.json").write_text(json.dumps(report, indent=2) + "\n")
        print("PASS: " + "; ".join(report["checks"]))
    finally:
        compose("kill", "-s", "SIGCONT", "worker", check=False)
        compose("down", "-v", "--remove-orphans")


if __name__ == "__main__":
    main()

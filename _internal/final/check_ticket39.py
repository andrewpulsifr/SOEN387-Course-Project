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

    def http(path):
        try:
            response = urlopen(Request(origin + path), timeout=8)
        except HTTPError as error:
            response = error
        with response:
            return response.status

    try:
        compose("up", "-d", "--build", "--wait", "--wait-timeout", "90")
        assert all(health(name) == "healthy" for name in ("db", "api", "worker", "price-provider"))
        assert http("/health/live") == http("/health/ready") == 200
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
            assert http("/health/live") == 200
            assert http("/health/ready") == 503
            wait_for(lambda: health("worker") == "unhealthy")
        finally:
            compose("start", "db")
        wait_for(lambda: health("worker") == "healthy" and health("api") == "healthy")
        print("PASS: clean startup, four healthy services, internal provider, stale loop, database loss/recovery")
    finally:
        compose("kill", "-s", "SIGCONT", "worker", check=False)
        compose("down", "-v", "--remove-orphans")


if __name__ == "__main__":
    main()

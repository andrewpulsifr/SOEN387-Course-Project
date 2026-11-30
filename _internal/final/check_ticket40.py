"""Manually invoked Compose operator acceptance, isolated from the main volumes.

python3 _internal/final/check_ticket40.py
Uses only .env.example values. All operator actions use the documented CLI.
"""

import json
import os
from pathlib import Path
import subprocess
import uuid

from check_ticket39 import free_port, wait_for

ROOT = Path(__file__).resolve().parents[2]


def main():
    project = "clearfolio-ticket40-" + uuid.uuid4().hex[:8]
    env = dict(os.environ)
    for line in (ROOT / ".env.example").read_text().splitlines():
        if line and not line.startswith("#"):
            key, value = line.split("=", 1)
            env[key] = value
    env.update(API_PORT=str(free_port()), DB_PORT=str(free_port()),
               PRICE_PROVIDER_CONTROL_ENABLED="1", CLEARFOLIO_PROVIDER_TIMEOUT="0.1")
    command = ["docker", "compose", "--env-file", str(ROOT / ".env.example"),
               "-p", project, "-f", str(ROOT / "compose.yaml")]

    def compose(*args):
        result = subprocess.run([*command, *args], env=env, cwd=ROOT,
                                capture_output=True, text=True, timeout=180)
        if result.returncode:
            raise AssertionError("Compose operation failed: " + " ".join(args[:2]))
        return result.stdout.strip()

    def provider(path, body=None, credential="CONTROL", key=None):
        # Credentials stay inside the provider process; only evidence is returned.
        code = ("import json,os,urllib.request; from urllib.error import HTTPError; "
                "request=urllib.request.Request('http://price-provider:8001' + " + repr(path) +
                ", data=" + ("None" if body is None else repr(json.dumps(body).encode())) +
                ", headers={'Content-Type':'application/json', 'X-" +
                {"CONTROL": "Control-Key", "API": "Api-Key", "INSPECTION": "Inspection-Key"}[credential] +
                "':os.environ['PRICE_PROVIDER_" + credential + "_KEY'], 'Idempotency-Key':" + repr(key or "") + "});\n"
                "try: response=urllib.request.urlopen(request)\n"
                "except HTTPError as error: response=error\n"
                "print(json.dumps([response.status, json.load(response)]))")
        return json.loads(compose("exec", "-T", "price-provider", "python3", "-c", code))

    def sql(query):
        return compose("exec", "-T", "db", "psql", "-U", "clearfolio", "-Atc", query)

    def row(scenario):
        return json.loads(sql("SELECT to_jsonb(o) FROM outbox o WHERE scenario_id = " + str(scenario)))

    def operator(action, scenario, *args):
        return json.loads(compose("run", "--rm", "--no-deps", "-e", "PRICE_PROVIDER_INSPECTION_KEY",
                                  "api", "python3", "-m", "clearfolio.operator", action, str(scenario), *args))

    def dead(captured, scenario):
        # Submit through real API inside Compose; only the scenario ID leaves it.
        for operation in ("capture", "void"):
            mode = "timeout" if captured and operation == "capture" else "503"
            body = {"mode": mode, "times": 3, "operation": operation}
            if mode == "timeout":
                body["delay"] = 0.3
            assert provider("/_control", body)[0] == 200
        code = ("import json,urllib.request; from clearfolio.auth import TokenAuth; "
                "headers={'Authorization':'Bearer '+TokenAuth.from_environment().mint('g1-member'), 'Content-Type':'application/json', "
                "'X-Request-ID':'ticket40-" + str(scenario) + "'}; "
                "post=lambda path,body: json.load(urllib.request.urlopen(urllib.request.Request("
                "'http://api:8000'+path,data=json.dumps(body).encode(),headers=headers))); "
                "proposal=post('/groups/1/proposals',{'side':'BUY','securityId':'B','quantity':1}); "
                "print(post('/groups/1/proposals/'+str(proposal['proposalId'])+'/scenarios',{})['scenarioId'])")
        actual = int(compose("exec", "-T", "api", "python3", "-c", code))
        assert actual == scenario
        wait_for(lambda: row(scenario)["status"] == "dead")
        assert row(scenario)["dead_letter"]["code"] == "CAPTURE_UNRESOLVED"

    report = {"checks": [], "findings": []}
    try:
        compose("up", "-d", "--build", "--wait", "--wait-timeout", "90")
        dead(True, 1)
        before = row(1)
        evidence = operator("inspect", 1)
        assert evidence["chargeCount"] == 1 and row(1) == before
        captured = operator("record", 1, "--operator", "demo-operator")
        assert captured["disposition"] == "CONFIRMED_CAPTURED"
        report["findings"].append(captured)
        dead(False, 2)
        assert provider("/voids", {"snapshotKey": "scenario-2"}, "API", "void-2")[0] == 200
        uncharged = operator("record", 2, "--operator", "demo-operator")
        assert uncharged["disposition"] == "CONFIRMED_UNCHARGED"
        report["findings"].append(uncharged)
        compose("restart", "price-provider")
        compose("up", "-d", "--wait", "--no-recreate", "price-provider")
        unknown = operator("record", 1, "--operator", "demo-operator", "--follow-up",
                           "Escalate lost provider evidence; retain earlier confirmed capture")
        assert unknown["disposition"] == "UNKNOWN" and unknown["followUpRequired"]
        assert unknown["evidence"]["providerInstance"] != captured["evidence"]["providerInstance"]
        report["findings"].append(unknown)
        after = row(1)
        report["originalOutbox"] = before
        report["recordedOutbox"] = after
        assert {k: v for k, v in before.items() if k != "dead_letter"} == {
            k: v for k, v in after.items() if k != "dead_letter"}
        assert after["dead_letter"]["operatorFindings"] == [captured, unknown]
        assert after["dead_letter"]["originalReason"] == before["dead_letter"]["originalReason"]
        # The operator's evidence remains durable across a PostgreSQL restart.
        compose("restart", "db")
        compose("up", "-d", "--wait", "--no-recreate", "db")
        assert row(1) == after
        assert sql("SELECT status FROM scenarios WHERE id = 1") == "FAILED"
        # A fresh key after provider restart can incur a distinct charge.
        assert provider("/snapshots", {}, "API", "scenario-999")[0] == 200
        assert provider("/captures", {"snapshotKey": "scenario-999"}, "API", "capture-999")[0] == 200
        assert operator("inspect", 999)["chargeCount"] == 1
        logs = compose("logs", "--no-log-prefix", "api", "worker", "price-provider")
        serialized = json.dumps(report)
        for setting in ("PRICE_PROVIDER_API_KEY", "PRICE_PROVIDER_CONTROL_KEY", "PRICE_PROVIDER_INSPECTION_KEY"):
            assert env[setting] not in logs + serialized
        report["checks"] = ["read-only inspect", "confirmed captured", "confirmed uncharged",
                            "restart yields unknown with follow-up", "original failure and counts preserved",
                            "findings survive PostgreSQL restart", "fresh key can charge again",
                            "credentials absent from evidence and logs"]
        (ROOT / "_internal/final/ticket-40-live.json").write_text(json.dumps(report, indent=2) + "\n")
        print("PASS: 8 acceptance groups, 0 skipped; sanitized evidence retained")
    finally:
        compose("down", "-v", "--remove-orphans")


if __name__ == "__main__":
    main()

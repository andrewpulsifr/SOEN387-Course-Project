"""Populate a freshly launched ClearFolio demo with seven Group 1 examples."""

import argparse
import fcntl
from http.cookiejar import CookieJar
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen

import psycopg

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from clearfolio.domain import Trade, apply_trade
from clearfolio.fixture import select_fixture
from scripts import demo
from scripts.run_worker_recovery import provider_request, require, wait_for

GROUP = "/groups/1"
AUTHOR = "g1-member"
REVIEWER = "g1-approver1"


def http(origin, path, body=None, *, expected=200, headers=None, send=urlopen):
    request = Request(origin + path, headers={"Content-Type": "application/json", **(headers or {})},
                      data=json.dumps(body).encode() if body is not None else None)
    try:
        with send(request, timeout=8) as response:
            require(response.status == expected, f"{path}: expected HTTP {expected}, got {response.status}")
            return json.load(response) if expected != 204 else None
    except HTTPError as error:
        raise RuntimeError(f"{path}: expected HTTP {expected}, got {error.code}") from None


def sign_in(origin, username, passcodes):
    passcode = passcodes.get(username)
    require(isinstance(passcode, str) and passcode, f"Missing configured passcode for {username}")
    opener = build_opener(HTTPCookieProcessor(CookieJar()))
    http(origin, "/demo/session", {"username": username, "passcode": passcode}, expected=204,
         send=opener.open)
    profile = http(origin, "/demo/bootstrap", send=opener.open)
    require(profile["subject"] == username, "Unexpected demo identity")
    return profile["token"]


def trade_terms(quantity, side="BUY", security="C"):
    return {"side": side, "securityId": security, "quantity": quantity}


class SeedDemo:
    def __init__(self, project, api_port, operator_port):
        self.project = project
        self.api_port = api_port
        self.origin = f"http://127.0.0.1:{api_port}"
        self.operator = f"http://127.0.0.1:{operator_port}"
        self.env = demo.compose_env(api_port, demo.DEFAULT_DB_PORT, "seed-read-only", "seed-read-only")
        self.env.update(CLEARFOLIO_DEMO_PROJECT=project, CLEARFOLIO_OPERATOR_PORT=str(operator_port))
        self.operator_project = ("clearfolio-payment-browser" if project == demo.DEFAULT_PROJECT
                                 else f"{project}-operator")

    def compose(self, *args):
        return demo.run(demo.compose_command(self.project, *args), self.env).strip()

    def verify_target(self):
        require(demo.published_origin(self.project, self.env) == self.origin,
                "The selected port is not the published API of this demo project")
        launch_id = self.compose("exec", "-T", "api", "printenv", "CLEARFOLIO_DEMO_LAUNCH_ID")
        require(bool(launch_id) and demo.verify_listener(self.origin, launch_id),
                "The selected listener is not the ready launcher-managed demo API")
        binding = self.compose("port", "db", "5432")
        require(re.fullmatch(r"127\.0\.0\.1:\d+", binding), "Expected a loopback demo database")
        self.db_port = binding.rpartition(":")[2]
        self.database = f"postgresql://clearfolio:clearfolio@{binding}/clearfolio"

    def read(self, sql, parameters=()):
        with psycopg.connect(self.database, connect_timeout=3,
                             options="-c statement_timeout=3000") as connection:
            connection.read_only = True
            return connection.execute(sql, parameters).fetchall()

    def assets(self):
        return self.read("""
            SELECT p.cash_cents, p.version,
                   (SELECT jsonb_object_agg(security_id, quantity) FROM holdings WHERE group_id = 1),
                   COALESCE((SELECT jsonb_agg(ledger ORDER BY id)
                             FROM ledger_transactions ledger WHERE group_id = 1), '[]'::jsonb)
            FROM portfolios p WHERE p.group_id = 1
        """)[0]

    def require_fresh(self):
        populated, = self.read("""
            SELECT EXISTS (SELECT FROM proposals) OR EXISTS (SELECT FROM scenarios)
                   OR EXISTS (SELECT FROM ledger_transactions) OR EXISTS (SELECT FROM outbox)
                   OR EXISTS (SELECT FROM portfolios WHERE version <> 0)
        """)[0]
        require(not populated and self.assets() == (10000, 0, {"A": 1}, []),
                f"The demo database is not fresh. To reset this project, run\n"
                f"python3 scripts/demo.py --fresh --project {self.project} "
                f"--api-port {self.api_port} --db-port {self.db_port}")

    def start_operator(self):
        demo.run(["docker", "compose", "--env-file", "/dev/null", "-p", self.operator_project,
                  "-f", str(ROOT / "_internal/operator_browser/compose.yaml"),
                  "up", "-d", "--pull", "never"], self.env)
        require(not self.operator_rows(), "Expected an empty operator view before seeding")

    def operator_rows(self):
        # The operator helper's Gunicorn process can start after Compose returns.
        def read():
            try:
                return http(self.operator, "/api/scenarios")["scenarios"]
            except OSError:
                return None

        return wait_for(read, lambda rows: rows is not None, "operator browser", timeout=15)

    def api(self, path, body=None, *, subject=AUTHOR, expected=200, key=None):
        headers = {"Authorization": "Bearer " + self.tokens[subject]}
        if key is not None:
            headers["Idempotency-Key"] = key
        return http(self.origin, GROUP + path, body, expected=expected, headers=headers)

    def draft(self, quantity, side="BUY"):
        return self.api("/proposals", trade_terms(quantity, side), expected=201)["proposalId"]

    def review(self, proposal, verdict="APPROVE"):
        body = {"verdict": verdict, "expectedRevision": 1}
        if verdict == "REQUEST_CHANGES":
            body["reason"] = "Revise the example quantity."
        return self.api(f"/proposals/{proposal}/reviews", body, subject=REVIEWER)

    def admit(self, proposal):
        return self.api(f"/proposals/{proposal}/scenarios", {"expectedRevision": 1}, expected=202)

    def terminal(self, accepted, status):
        path = accepted["statusUrl"].removeprefix(GROUP)
        result = wait_for(lambda: self.api(path), lambda body: body["status"] in {"READY", "FAILED"},
                          f"scenario {accepted['scenarioId']}")
        require(result["status"] == status and result["fixtureVersion"] == "prices-demo-v2",
                f"Scenario {accepted['scenarioId']} did not reach {status} on prices-demo-v2")
        return result

    def fault(self, proposal, controls):
        self.compose("stop", "worker")
        try:
            accepted = self.admit(proposal)
            scenario = accepted["scenarioId"]
            for operation, mode, prefix, times in controls:
                provider_request(self.compose, "/_control", {"operation": operation, "mode": mode,
                                 "key": f"{prefix}-{scenario}", "times": times})
        finally:
            self.compose("start", "worker")
        return self.terminal(accepted, "FAILED")

    def require_draft(self, proposal, revision, review, quantity, side="BUY"):
        history = self.api(f"/proposals/{proposal}/revisions")
        current = history["proposal"]
        require(history["currentRevision"] == revision and current["state"] == "DRAFT"
                and current["reviewStatus"] == review and current["draftVersion"] == 1
                and all(current[field] == value for field, value in trade_terms(quantity, side).items()),
                f"Unexpected draft state for proposal {proposal}")
        return history

    def seed(self, passcodes):
        self.verify_target()
        self.require_fresh()
        require(self.compose("exec", "-T", "price-provider", "printenv",
                             "PRICE_PROVIDER_CONTROL_ENABLED") == "1",
                "Prepare the demo images and relaunch with provider controls")
        self.tokens = {subject: sign_in(self.origin, subject, passcodes) for subject in (AUTHOR, REVIEWER)}
        self.start_operator()

        committed = self.draft(1)
        result = self.terminal(self.admit(committed), "READY")
        self.review(committed)
        receipt = self.api(f"/proposals/{committed}/commit",
                           {"scenarioId": result["scenarioId"], "expectedVersion": 0, "expectedRevision": 1},
                           expected=201, key="presenter-seed-apply")
        saved = self.api(f"/proposals/{committed}/receipt")
        require(saved["receipt"] == receipt and saved["scenarioId"] == result["scenarioId"],
                "The commit receipt did not persist")
        baseline = self.assets()
        require(baseline[:3] == (9000, 1, {"A": 1, "C": 1})
                and [row["id"] for row in baseline[3]] == [receipt["transactionId"]],
                "Unexpected portfolio or ledger after seeded BUY 1 C")

        unreviewed = self.draft(1)
        draft = self.require_draft(unreviewed, 1, "UNREVIEWED", 1)["proposal"]
        require(not draft["scenarios"] and not draft["reviews"], "The unreviewed draft is not empty")

        revised = self.draft(2)
        self.terminal(self.admit(revised), "READY")
        self.review(revised, "REQUEST_CHANGES")
        self.api(f"/proposals/{revised}/revisions", {"expectedRevision": 1, **trade_terms(3)})
        history = self.require_draft(revised, 2, "CHANGES_REQUESTED", 3)
        require(history["revisions"][0]["reviews"][0]["verdict"] == "REQUEST_CHANGES",
                "The initial change request is missing from revision history")

        approved = self.draft(1, "SELL")
        analysis = self.terminal(self.admit(approved), "READY")
        self.review(approved)
        draft = self.require_draft(approved, 1, "APPROVED", 1, "SELL")["proposal"]
        require(analysis["portfolioVersion"] == baseline[1] and draft["reviews"][0]["reviewer"] == REVIEWER,
                "The approved trade needs an independent approval and a current analysis")
        fixture = select_fixture("prices-demo-v2")
        for trade, expected in ((Trade("SELL", "C", 1), (10000, {"A": 1})),
                                (Trade("BUY", "C", 1), (8000, {"A": 1, "C": 2})),
                                (Trade("SELL", "A", 1), (19000, {"C": 1}))):
            require(apply_trade(baseline[0], baseline[2], trade, fixture) == expected,
                    f"Unexpected feasibility for {trade}")

        ready = self.draft(4)
        self.terminal(self.admit(ready), "READY")

        failed = self.draft(5)
        result = self.fault(failed, [("snapshot", "malformed", "scenario", 1)])
        scenario = result["scenarioId"]
        hold = provider_request(self.compose, f"/holds/scenario-{scenario}")
        require(result["failure"]["code"] == "PRICE_DATA_INVALID"
                and hold["status"] == "VOIDED" and hold["chargeCount"] == 0
                and self.job(scenario) == [("done", 1, 1, None)]
                and self.assets() == baseline, "Malformed snapshot did not resolve without asset effects")

        dead = self.draft(6)
        result = self.fault(dead, [("capture", "503", "capture", 3), ("void", "503", "void", 3)])
        scenario = result["scenarioId"]
        require(result["failure"]["code"] == "ANALYSIS_REQUIRES_SUPPORT"
                and self.job(scenario) == [("dead", 3, 3, "CAPTURE_UNRESOLVED")]
                and self.assets() == baseline, "Dead-letter state or unchanged assets could not be verified")
        require(any(row["scenarioId"] == str(scenario) and row["proposalId"] == str(dead)
                    and row["needsReview"] for row in self.operator_rows()),
                "The operator view does not list the dead letter as Needs review")
        return [
            ("Unreviewed draft", unreviewed), ("Changes requested (revision 2)", revised),
            ("Approved draft", approved), ("READY analysis", ready), ("FAILED analysis", failed),
            ("Committed with receipt", committed), (f"Dead letter (operator scenario #{scenario})", dead),
        ]

    def job(self, scenario):
        return self.read("""
            SELECT status, attempts, void_attempts, dead_letter->>'code'
            FROM outbox WHERE scenario_id = %s
        """, (scenario,))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=demo.DEFAULT_PROJECT)
    parser.add_argument("--api-port", default=demo.DEFAULT_API_PORT, type=int)
    parser.add_argument("--operator-port", default=8388, type=int)
    args = parser.parse_args()
    if not re.fullmatch(r"clearfolio-demo(?:-[a-z0-9][a-z0-9-]*)?", args.project):
        parser.error("Select a clearfolio-demo or clearfolio-demo-* project")
    seed = SeedDemo(args.project, args.api_port, args.operator_port)
    try:
        passcodes = json.loads(os.environ.get("CLEARFOLIO_DEMO_PASSCODES", "{}"))
        require(isinstance(passcodes, dict), "Set CLEARFOLIO_DEMO_PASSCODES to the launcher's passcode map")
        with (Path(tempfile.gettempdir()) / f"{args.project}-seed.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            entries = seed.seed(passcodes)
    except (AssertionError, RuntimeError, ValueError, OSError, psycopg.Error) as error:
        print(f"Demo seed failed: {error}", file=sys.stderr)
        return 1
    print("Group 1: CAD90, A×1 and C×1, version 1, one ledger entry.")
    print(f"{'State':<34}  Workspace")
    for label, proposal in entries:
        print(f"{label:<34}  {seed.origin}/workspace/groups/1/proposals/{proposal}")
    print(f"Operator view (Needs review): {seed.operator}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Press-space presenter console; run from the checkout after seed_demo.py.

python3 _internal/final/demo/presenter.py
Use the launcher's private CLEARFOLIO_DEMO_PASSCODES environment. Never project
that environment. --auto executes terminal cues, not the two-profile workflow.
No startup, reset, migration or project teardown is performed by this runner.
"""

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from http.cookiejar import CookieJar
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import termios
import time
import tty
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts import demo


@dataclass(frozen=True)
class Step:
    title: str
    reason: str
    action: str
    evidence: str
    link: str
    command: str = ""
    browser: bool = False


def link_inventory(api_port, operator_port):
    return {
        "workspace": f"http://127.0.0.1:{api_port}/",
        "api": f"http://127.0.0.1:{api_port}/docs",
        "operator": f"http://127.0.0.1:{operator_port}/",
        "passcode": (ROOT / "docs/workspace-demo.md").as_uri() + "#prepare-online",
        "guide": (ROOT / "_internal/learning/final-demo.md").as_uri(),
        "sequence": (ROOT / "_internal/final/demo/sequence.md").as_uri(),
        "slides": (ROOT / "_internal/final/demo/slides.html").as_uri(),
        "defense": (ROOT / "_internal/final/demo/defense.md").as_uri(),
        "race": (ROOT / "tests/run_races.py").as_uri(),
        "seed": (ROOT / "_internal/final/demo/seed_demo.py").as_uri(),
        "runner": Path(__file__).as_uri(),
    }


def catalogue():
    return [
        Step("Three slides", "CP-23: product, architecture, hardest problem.",
             "Present the three local slides; reserve time for individual defense.",
             "Explain independent review, outbox and the paid-snapshot crash window.", "slides", browser=True),
        Step("Seeded baseline", "CP-33: live integration evidence before the walkthrough.",
             "Read readiness, Group 1 portfolio, proposals and ledger; inspect the seven seeded examples.",
             "Before live Apply: CAD90, A×1/C×1, v1, one ledger row.", "seed", "baseline"),
        Step("Pause worker", "CP-23: distinguish admission from completion.",
             "Stop only this demo project's worker before A selects Analyze.",
             "API and provider remain available; worker is stopped.", "guide", "pause"),
        Step("A drafts and analyzes", "CP-33: admission is a real HTTP 202.",
             "In profile A (g1-member), draft BUY 1 C. Open Network Response, then select Analyze proposal.",
             "202 supplies scenarioId/statusUrl; the subsequent GET shows QUEUED. Keep the same proposal URL.",
             "workspace", browser=True),
        Step("Resume worker", "CP-33: integration succeeds off the request path.",
             "Start the same worker; return to profile A and wait for READY.",
             "The same scenario becomes READY without applying a trade.", "guide", "resume"),
        Step("Compare saved analysis", "CP-23: explain the saved comparison and units.",
             "In A, inspect Current/Proposed, charts and Provenance and method.",
             "Proposed CAD80, A×1/C×2; growth index 100, daily decimal volatility and 20-return rolling window.",
             "workspace", browser=True),
        Step("B requests changes; A revises", "CP-23: independent review gates Apply.",
             "In B (g1-approver1), refresh lists, then Awaiting my review → A's proposal → Request changes with reason. "
             "In A refresh, Save revision as SELL 1 A; expand Revision history.",
             "Same URL, current revision 2, prior BUY terms, saved analysis and review retained.", "guide", browser=True),
        Step("B approves and is refused Apply", "CP-23: author-only Apply is the security witness.",
             "In A analyze revision 2 to READY. In B refresh, select its READY result, approve, "
             "then Commit proposal and confirm; inspect Request and result details.",
             "B's real POST returns 403 FORBIDDEN; no portfolio or ledger change.", "guide", browser=True),
        Step("A applies and reloads", "CP-33: finish the live workflow.",
             "In A refresh, select revision-2 READY, confirm Commit proposal, then reload the receipt.",
             "201 persisted receipt; CAD190, C×1, v2, two ledger rows. Saved comparison stays at v1.",
             "workspace", browser=True),
        Step("Live portfolio and receipts", "CP-33: durable evidence follows the browser trade.",
             "Read portfolio, ledger and persisted receipts from this live project.",
             "Compare observed values with the preceding browser cue; auto alone leaves the seed baseline.",
             "api", "receipts"),
        Step("Request correlation", "CP-23: follow admission through worker/provider.",
             "Read a stored scenario's request ID; show only matching Compose JSON events.",
             "http.request, job.claimed, provider.call and job.ready share the request ID.", "sequence", "logs"),
        Step("One snapshot 503 recovers", "CP-33: a live failure is handled gracefully.",
             "Use a fresh BUY 1 C draft; pause worker, admit, arm one scoped snapshot 503, resume and poll.",
             "Same scenario reaches READY on attempt 2, one charge; portfolio and ledger unchanged.", "runner", "failure"),
        Step("Operator follow-up", "CP-23: show where automated recovery ends.",
             "Open the operator view and inspect the seeded Needs review case and ordinary FAILED case.",
             "CAPTURE_UNRESOLVED needs human investigation; provider state is volatile. Never claim global exactly-once.",
             "operator", browser=True),
        Step("Protected shared cash race", "CP-23 / DoD 1: concurrent trades cannot oversell.",
             "Execute tests/run_races.py against generated disposable databases in this project's PostgreSQL.",
             "Show both responses, CAD20/C8/v1/one ledger row and harness exit status; unsafe control is test-only.",
             "race", "race"),
        Step("Individual defense", "CP-23: explain and modify the indicated code.",
             "Open the instructor's chosen code. Explain the boundaries; make the requested small change and run its focused check.",
             "Use the separate practice copy for the prepared exercise; preserve the live demo. No defense is claimed by auto.",
             "defense", browser=True),
    ]


@contextmanager
def terminal_input():
    """Keep single-key input active through commands, restoring the terminal on exit."""
    fd = sys.stdin.fileno()
    settings = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd, termios.TCSANOW)
        yield
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, settings)


def keypress():
    return sys.stdin.read(1)


def present(steps, links, execute, *, auto=False, key=keypress, output=sys.stdout, on_skip=None):
    def say(text):
        print(text, file=output, flush=True)

    say("Welcome to ClearFolio — presenter console")
    for name, link in links.items():
        say(f"{name}: {link}")
    say("Passcode hint: use each Writer's private launcher passcode; values are never displayed.")
    say("Space: advance / b: back / r: retry / q: quit. Failed command: r retry / s skip.")
    if not auto:
        while True:
            choice = key()
            if choice in {"q", ""}:
                return 0
            if choice == " ":
                break
    index, failures = 0, set()
    completed = set()
    retry = False
    while index < len(steps):
        step = steps[index]
        say(f"\n[{index + 1}/{len(steps)}] {step.title}\nPurpose: {step.reason}\n"
            f"Action: {step.action}\nEvidence to inspect: {step.evidence}\nSource: {links.get(step.link, step.link)}")
        if auto and step.browser:
            say("BROWSER CUE NOT PERFORMED (--auto is terminal-only).")
        elif index not in completed or retry:
            try:
                execute(step) if not step.browser else say("Perform this cue in the two existing browser profiles, then press Space.")
                completed.add(index)
                failures.discard(index)
                if step.command == "pause":
                    # A repeated pause invalidates the later paired resume.
                    completed.difference_update(i for i, later in enumerate(steps)
                                                if i > index and later.command == "resume")
            except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as error:
                say(f"COMMAND FAILED: {error}\nr: retry / s: skip / b: back / q: quit")
                failures.add(index)
                if auto:
                    return 1
        retry = False
        if auto:
            index += 1
            continue
        while True:
            choice = key()
            if choice == "q" or choice == "":
                return int(bool(failures))
            if choice == "b":
                index = max(0, index - 1)
                break
            if choice == "r":
                retry = True
                break
            if choice == "s" and index in failures:
                try:
                    if on_skip is not None:
                        on_skip()
                except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as error:
                    say(f"CLEANUP FAILED: {error}\nr: retry / s: retry cleanup / q: quit")
                    continue
                say("SKIPPED after failure; this run is incomplete.")
                index += 1
                break
            if choice == " " and index not in failures:
                index += 1
                break
    say("Terminal cues finished. Browser/defense cues require separate presenter rehearsal.")
    return int(bool(failures))


class LiveEvidence:
    def __init__(self, project, api_port, operator_port):
        self.project = project
        self.origin = f"http://127.0.0.1:{api_port}"
        self.env = demo.compose_env(api_port, demo.DEFAULT_DB_PORT, "read-only", "read-only")
        self.tokens = {}
        self.paused = False
        self.failure_proposal = None
        self.failure_scenario = None
        self.failure_armed = False
        self.failure_assets = None
        self.run_id = "presenter-" + uuid4().hex

    def compose(self, *args):
        # Docker exec otherwise inherits the console and can consume navigation keys.
        result = subprocess.run(demo.compose_command(self.project, *args), cwd=ROOT, env=self.env,
                                stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise RuntimeError(f"Compose {args[0]} failed (exit {result.returncode}):\n"
                               + (result.stderr or result.stdout).strip())
        return result.stdout.strip()

    def verify(self):
        if demo.published_origin(self.project, self.env) != self.origin:
            raise RuntimeError("Selected API port does not belong to this demo project")
        launch = self.compose("exec", "-T", "api", "printenv", "CLEARFOLIO_DEMO_LAUNCH_ID")
        if not launch or not demo.verify_listener(self.origin, launch):
            raise RuntimeError("Selected API is not the ready launcher-managed demo")

    def api(self, path, body=None, *, key=None, expected=200):
        if not self.tokens:
            passcodes = json.loads(os.environ.get("CLEARFOLIO_DEMO_PASSCODES", "{}"))
            if not isinstance(passcodes, dict) or not passcodes.get("g1-member"):
                raise RuntimeError("Set the launcher's private CLEARFOLIO_DEMO_PASSCODES; no values are printed")
            opener = build_opener(HTTPCookieProcessor(CookieJar()))
            data = json.dumps({"username": "g1-member", "passcode": passcodes["g1-member"]}).encode()
            try:
                with opener.open(Request(self.origin + "/demo/session", data=data,
                                         headers={"Content-Type": "application/json"}), timeout=8):
                    pass
                with opener.open(self.origin + "/demo/bootstrap", timeout=8) as response:
                    self.tokens["author"] = json.load(response)["token"]
            except HTTPError as error:
                raise RuntimeError(f"Private sign-in failed: HTTP {error.code}") from None
        headers = {"Authorization": "Bearer " + self.tokens["author"], "Content-Type": "application/json",
                   "X-Request-ID": self.run_id}
        if key:
            headers["Idempotency-Key"] = self.run_id + "-" + key
        request = Request(self.origin + path, data=None if body is None else json.dumps(body).encode(), headers=headers)
        try:
            with urlopen(request, timeout=8) as response:
                if response.status != expected:
                    raise RuntimeError(f"{path}: expected {expected}, got {response.status}")
                return json.load(response)
        except HTTPError as error:
            raise RuntimeError(f"{path}: HTTP {error.code}") from None

    def sql(self, query):
        return self.compose("exec", "-T", "db", "psql", "-U", "clearfolio", "-d", "clearfolio",
                            "-XAt", "-v", "ON_ERROR_STOP=1", "-c", "BEGIN READ ONLY; " + query + "; COMMIT")

    def assets(self):
        return self.sql("SELECT json_build_object('cashCents',cash_cents,'version',version,"
                        "'holdings',(SELECT json_agg(h ORDER BY security_id) FROM holdings h WHERE group_id=1),"
                        "'ledger',(SELECT json_agg(l ORDER BY id) FROM ledger_transactions l WHERE group_id=1)) "
                        "FROM portfolios WHERE group_id=1")

    def pause(self):
        # Only take responsibility for a running worker; never start one stopped by someone else.
        if not self.paused:
            running = self.compose("ps", "--status", "running", "--quiet", "worker")
            if not running:
                raise RuntimeError("Worker is already stopped; start it before beginning this cue")
            self.paused = True
        # Keep cleanup responsibility if stop fails, but retry the idempotent stop.
        self.compose("stop", "worker")
        print(f"{self.project}: worker stopped")

    def resume(self):
        if self.paused:
            self.compose("start", "worker")
            self.paused = False
        print(f"{self.project}: worker available")

    def logs(self, request_id=None):
        if request_id is None:
            value = self.sql("SELECT inputs->>'requestId' FROM scenarios WHERE status='READY' ORDER BY id DESC LIMIT 1")
            rows = [line for line in value.splitlines() if line not in {"BEGIN", "COMMIT"}]
            if not rows:
                raise RuntimeError("No READY scenario for request correlation; seed the demo first")
            request_id = rows[0]
        events = []
        for line in self.compose("logs", "--no-color", "--no-log-prefix", "api", "worker", "price-provider").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("requestId") == request_id:
                events.append(event)
                print(json.dumps(event, sort_keys=True))
        if not {"http.request", "job.claimed", "provider.call", "job.ready"} <= {e.get("event") for e in events}:
            raise RuntimeError(f"Incomplete Compose trace for request ID {request_id}")
        return events

    def provider(self, path, body=None):
        script = """import json, os, sys
from urllib.request import Request, urlopen
path, body = json.loads(sys.argv[1])
header, setting = ('X-Inspection-Key', 'PRICE_PROVIDER_INSPECTION_KEY') if body is None else ('X-Control-Key', 'PRICE_PROVIDER_CONTROL_KEY')
request = Request('http://127.0.0.1:8001' + path,
                  data=json.dumps(body).encode() if body is not None else None,
                  headers={header: os.environ[setting], 'Content-Type': 'application/json'})
with urlopen(request, timeout=8) as response:
    print(json.dumps(json.load(response)))
"""
        return json.loads(self.compose("exec", "-T", "price-provider", "python3", "-c", script,
                                       json.dumps([path, body])))

    def failure(self):
        if self.failure_assets is None:
            self.failure_assets = self.assets()
        if self.failure_proposal is None:
            self.failure_proposal = self.api("/groups/1/proposals", {"side": "BUY", "securityId": "C", "quantity": 1},
                                             key="failure-draft", expected=201)["proposalId"]
        if not self.failure_armed:
            self.pause()
            if self.failure_scenario is None:
                accepted = self.api(f"/groups/1/proposals/{self.failure_proposal}/scenarios", {"expectedRevision": 1},
                                    key="failure-analysis", expected=202)
                self.failure_scenario = accepted["scenarioId"]
            # A setup failure leaves this same scenario QUEUED for retry. Skip,
            # quit and interruption restore the worker through the console owner.
            control = {"operation": "snapshot", "mode": "503", "times": 1,
                       "key": f"scenario-{self.failure_scenario}"}
            self.provider("/_control", control)
            self.failure_armed = True
        if self.paused:
            self.resume()
        scenario = self.failure_scenario
        deadline = time.monotonic() + 45
        while True:
            result = self.api(f"/groups/1/scenarios/{scenario}")
            if result["status"] in {"READY", "FAILED"}:
                break
            if time.monotonic() > deadline:
                raise RuntimeError(f"Scenario {scenario} did not complete within 45 seconds; retry reads the same job")
            time.sleep(0.2)
        events = self.logs(self.run_id)
        snapshots = [e.get("status") for e in events if e.get("event") == "provider.call"
                     and e.get("operation") == "snapshots" and e.get("scenarioId") == scenario]
        job = self.sql(f"SELECT status,attempts FROM outbox WHERE scenario_id={int(scenario)}")
        hold = self.provider(f"/holds/scenario-{scenario}")
        if (result["status"] != "READY" or snapshots != [503, 200] or "done|2" not in job
                or hold["status"] != "CAPTURED" or hold["chargeCount"] != 1
                or self.assets() != self.failure_assets):
            raise RuntimeError("Failure recovery evidence did not match READY/attempt 2/unchanged assets")
        print(f"Scenario {scenario}: snapshot HTTP {snapshots}, {job}, chargeCount={hold['chargeCount']}; assets/ledger unchanged")

    def race(self):
        binding = self.compose("port", "db", "5432")
        if not re.fullmatch(r"127\.0\.0\.1:\d+", binding):
            raise RuntimeError("Race database must be on loopback")
        before = self.assets()
        env = {**os.environ, "CLEARFOLIO_TEST_DATABASE_URL": f"postgresql://clearfolio:clearfolio@{binding}/clearfolio"}
        result = subprocess.run([sys.executable, "tests/run_races.py"], cwd=ROOT, env=env,
                                stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=180)
        # Harness prints no credentials; retain both actual responses and final state.
        print(result.stdout)
        print(result.stderr)
        print(f"Race exit status: {result.returncode}")
        if result.returncode or self.assets() != before:
            raise RuntimeError(f"Race failed or changed the demo assets (exit {result.returncode})")

    def execute(self, step):
        self.verify()
        if step.command == "baseline":
            print(json.dumps(self.api("/groups/1/portfolio"), sort_keys=True))
            print(json.dumps(self.api("/groups/1/proposals"), sort_keys=True))
            print(self.assets())
        elif step.command == "receipts":
            print(json.dumps(self.api("/groups/1/portfolio"), sort_keys=True))
            for proposal in self.api("/groups/1/proposals")["proposals"]:
                if proposal["state"] == "COMMITTED":
                    print(json.dumps(self.api(f"/groups/1/proposals/{proposal['proposalId']}/receipt"), sort_keys=True))
            print(self.assets())
        else:
            getattr(self, step.command)()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=demo.DEFAULT_PROJECT)
    parser.add_argument("--api-port", type=int, default=8387)
    parser.add_argument("--operator-port", type=int, default=8388)
    parser.add_argument("--auto", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"clearfolio-demo(?:-[a-z0-9][a-z0-9-]*)?", args.project):
        parser.error("Use a clearfolio-demo or clearfolio-demo-* project")
    if not args.auto and not sys.stdin.isatty():
        parser.error("Interactive mode requires a terminal; use --auto for terminal-only verification")
    evidence = LiveEvidence(args.project, args.api_port, args.operator_port)
    try:
        if args.auto:
            return present(catalogue(), link_inventory(args.api_port, args.operator_port), evidence.execute, auto=True)
        with terminal_input():
            return present(catalogue(), link_inventory(args.api_port, args.operator_port), evidence.execute,
                           on_skip=lambda: evidence.resume() if evidence.paused else None)
    except KeyboardInterrupt:
        return 130
    finally:
        evidence.resume() if evidence.paused else None


if __name__ == "__main__":
    sys.exit(main())

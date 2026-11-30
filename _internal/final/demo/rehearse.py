"""Real HTTP rehearsal on two disposable, prebuilt Compose projects.

python3 _internal/final/demo/rehearse.py --run-dir /tmp/clearfolio-43-run
Add --paced for the ten-minute presentation schedule (including defense reserve).
All recordings/logs stay outside the repo. Never reads .env or resets main data.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager, redirect_stdout
import json
from pathlib import Path
import sys
from threading import Barrier
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import psycopg

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.run_worker_recovery import ComposeProof, require, run_capture, wait_for


def verify_race(responses, state):
    require(sorted(status for status, _ in responses) == [201, 409], "Race needs one winner")
    receipt = next(body for status, body in responses if status == 201)
    stale = next(body for status, body in responses if status == 409)
    require(stale["code"] == "STALE_PORTFOLIO" and stale["currentVersion"] == 1,
            "Loser was not stale at v1")
    require(receipt["cashCad"] == "20.00" and receipt["portfolioVersion"] == 1,
            "Receipt does not match protected trade")
    require(state == {"cash": 2000, "version": 1, "rows": 1, "spent": 8000, "shares": 8},
            "Ledger, holdings and shared cash do not reconcile")


def verify_failure(public, job, hold):
    require(public["status"] == "FAILED" and public["current"] is public["proposed"] is None
            and "history" not in public and public["failure"]["code"] == "PROVIDER_UNAVAILABLE",
            "Persistent capture failure is not visible as FAILED")
    require((job["attempts"], job["void_attempts"], job["job_status"], job["original_reason"])
            == (3, 1, "done", "PROVIDER_UNAVAILABLE"), "Unexpected durable retry/void evidence")
    require(hold["status"] == "VOIDED" and hold["chargeCount"] == 0, "Void not confirmed")


def verify_trace(events, request_id):
    names = {e["event"] for e in events if e.get("requestId") == request_id}
    require({"http.request", "job.claimed", "provider.call", "job.ready"} <= names,
            "Missing admission-to-provider-to-READY correlation")


def verify_timing(timings, elapsed):
    reserve = round(timings[-1]["elapsedSeconds"] - timings[-2]["elapsedSeconds"], 3)
    require(600 <= elapsed <= 720, "Paced run exceeded the demo slot")
    require(reserve >= 179.9, "Live work consumed the individual defense reserve")
    return reserve


class Recording:
    """Asciicast v2 of actual printed output, with measured event timestamps."""

    def __init__(self, path):
        self.path, self.output = path, sys.stdout

    def __enter__(self):
        self.started = time.monotonic()
        self.file = self.path.open("x")
        self.file.write(json.dumps({"version": 2, "width": 140, "height": 42,
                                   "timestamp": int(time.time()), "title": "ClearFolio real rehearsal"}) + "\n")
        self.redirect = redirect_stdout(self)
        self.redirect.__enter__()
        return self

    def write(self, value):
        self.output.write(value)
        self.file.write(json.dumps([round(time.monotonic() - self.started, 6), "o",
                                    value.replace("\n", "\r\n")]) + "\n")
        self.flush()
        return len(value)

    def flush(self):
        self.output.flush()
        self.file.flush()

    def __exit__(self, *args):
        self.redirect.__exit__(*args)
        self.file.close()


class Rehearsal(ComposeProof):
    @contextmanager
    def prebuilt_stack(self):
        # ComposeProof supplies .env.example values, unique project and port 0.
        # Build before the clock; no build/pull occurs in the measured demo.
        try:
            self.compose("build", "api", "worker", "price-provider", timeout=240)
            self.compose("up", "-d", "--no-build", "--pull", "never", "--wait",
                         "db", "api", "price-provider")
            self.url = "http://" + self.compose("port", "api", "8000")
            self.conninfo = "postgresql://clearfolio:clearfolio@" + self.compose("port", "db", "5432") + "/clearfolio"
            yield self
        finally:
            try:
                (self.run_dir / "services.log").write_text(self.compose("logs", "--no-color", "--no-log-prefix"))
            finally:
                self.compose("down", "--timeout", "3")  # Never deletes any volume.

    def http(self, path, body=None, *, subject="g1-member", key=None, expected=200,
             request_id="demo-43"):
        headers = {"Authorization": "Bearer " + self.auth.mint(subject),
                   "Content-Type": "application/json", "X-Request-ID": request_id}
        if key:
            headers["Idempotency-Key"] = key
        request = Request(self.url + path, headers=headers,
                          data=json.dumps(body).encode() if body is not None else None)
        try:
            response = urlopen(request, timeout=8)
        except HTTPError as error:
            response = error
        with response:
            value = json.load(response)
            allowed = expected if isinstance(expected, tuple) else (expected,)
            require(response.status in allowed, f"{path}: HTTP {response.status} {value}")
            return response.status, value, {k: response.headers.get(k) for k in ("Location", "X-Request-ID")}

    def say(self, label, value):
        self.record(label, observed=value)
        print(json.dumps(value, sort_keys=True), flush=True)

    def draft(self, group=1, author="g1-member", *, side="SELL", security="A", quantity=1):
        return self.http(f"/groups/{group}/proposals", {"side": side, "securityId": security,
                         "quantity": quantity}, subject=author, expected=201)[1]["proposalId"]

    def enqueue(self, proposal, group=1, author="g1-member", key=None):
        accepted = self.http(f"/groups/{group}/proposals/{proposal}/scenarios", {}, subject=author,
                             key=key, expected=202, request_id=f"demo-43-{proposal}")
        self.scenario = accepted[1]["scenarioId"]
        return accepted

    def terminal(self, accepted, subject="g1-member"):
        return wait_for(lambda: self.http(accepted[1]["statusUrl"], subject=subject)[1],
                        lambda b: b["status"] in {"READY", "FAILED"}, "terminal HTTP result")

    def review(self, proposal, group=1, verdict="APPROVE", reason=None):
        return self.http(f"/groups/{group}/proposals/{proposal}/reviews",
                         {"verdict": verdict, **({"reason": reason} if reason else {})},
                         subject=f"g{group}-approver1")[1]

    def apply(self, proposal, scenario, group=1, author="g1-member", key="apply", expected=201):
        return self.http(f"/groups/{group}/proposals/{proposal}/commit",
                         {"scenarioId": scenario, "expectedVersion": 0},
                         subject=author, key=key, expected=expected)[:2]


def workflow(proof):
    p = proof.draft(side="BUY", security="B")
    admitted = proof.enqueue(p, key="scenario-replay")
    queued = proof.http(admitted[1]["statusUrl"])[1]
    require(queued["status"] == "QUEUED", "Expected queued before worker starts")
    proof.say("QUEUED", queued)
    proof.compose("up", "-d", "--no-build", "--pull", "never", "--no-deps", "worker")
    result = proof.terminal(admitted)
    require(result["status"] == "READY" and result["fixtureVersion"] == "prices-demo-v2"
            and len(result["history"]["points"]) == 61, "Missing historical comparison")
    (proof.run_dir / "comparison.json").write_text(json.dumps(result, indent=2) + "\n")
    proof.say("READY-comparison", {"scenarioId": result["scenarioId"], "current": result["current"],
              "proposed": result["proposed"], "first": result["history"]["points"][0],
              "last": result["history"]["points"][-1]})
    queue = proof.http("/groups/1/proposals?awaiting=me", subject="g1-approver1")[1]
    require(p in [r["proposalId"] for r in queue["proposals"]], "Not in review queue")
    proof.say("review-queue", queue)
    proof.say("change-request", proof.review(p, verdict="REQUEST_CHANGES", reason="Explain the historical risk comparison"))
    blocked = proof.apply(p, result["scenarioId"], key="changes-block", expected=409)
    require(blocked[1]["code"] == "CHANGES_REQUESTED", "Change request did not gate Apply")
    proof.say("blocked-by-changes", blocked)
    proof.review(p)
    refused = proof.apply(p, result["scenarioId"], author="g1-approver1", key="not-author", expected=403)
    require(refused[1]["code"] == "FORBIDDEN", "Non-author not refused")
    proof.say("actual-non-author-refusal", refused)
    proof.say("author-receipt", proof.apply(p, result["scenarioId"], key="author-apply"))
    replay = proof.enqueue(p, key="scenario-replay")
    require(replay == admitted, "Keyed scenario replay changed status/body/location/correlation")
    proof.say("keyed-replay-after-apply", replay)
    logs = proof.compose("logs", "--no-color", "--no-log-prefix", "api", "worker", "price-provider")
    events = [json.loads(line) for line in logs.splitlines() if line.startswith("{")]
    correlation = f"demo-43-{p}"
    verify_trace(events, correlation)
    trace = [e for e in events if e.get("requestId") == correlation]
    proof.say("correlated-logs", trace)


def failures(proof):
    assets = proof.assets()
    for mode in ("503", "timeout", "persistent-capture"):
        proof.compose("stop", "worker")
        p = proof.draft()
        accepted = proof.enqueue(p)
        if mode == "persistent-capture":
            proof.provider("/_control", {"operation": "capture", "mode": "503", "times": 3,
                           "key": f"capture-{proof.scenario}"})
        else:
            proof.arm("snapshot", mode, **({"delay": 1} if mode == "timeout" else {}))
        proof.compose("start", "worker")
        result = proof.terminal(accepted)
        job, hold = proof.state(), proof.hold()
        if mode == "persistent-capture":
            verify_failure(result, job, hold)
        else:
            require(result["status"] == "READY" and job["attempts"] == 2
                    and hold["status"] == "CAPTURED" and hold["chargeCount"] == 1,
                    "Transient failure did not recover on the same scenario")
        require(proof.assets() == assets, "Failure handling changed assets")
        proof.say(mode, {"proposalId": p, "scenarioId": proof.scenario, "status": result["status"],
                  "failure": result.get("failure"), "attempts": job["attempts"],
                  "voidAttempts": job["void_attempts"], "provider": hold, "assetsUnchanged": True})


def race(proof):
    cases = []
    for author in ("g2-member", "g2-approver2"):
        p = proof.draft(2, author, side="BUY", security="C", quantity=8)
        accepted = proof.enqueue(p, 2, author)
        result = proof.terminal(accepted, author)
        require(result["status"] == "READY" and result["portfolioVersion"] == 0, "Race setup not READY v0")
        proof.review(p, 2)
        cases.append((p, result["scenarioId"], author))
    barrier = Barrier(2, timeout=5)
    def send(case):
        p, scenario, author = case
        barrier.wait()
        # The winner is deliberately not predetermined.
        return proof.apply(p, scenario, 2, author, key=f"race-{p}", expected=(201, 409))
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(send, cases))
    with psycopg.connect(proof.conninfo) as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        cash, version = conn.execute("SELECT cash_cents, version FROM portfolios WHERE group_id=2").fetchone()
        rows, spent = conn.execute("SELECT count(*), sum(amount_cents) FROM ledger_transactions WHERE group_id=2").fetchone()
        shares = conn.execute("SELECT quantity FROM holdings WHERE group_id=2 AND security_id='C'").fetchone()[0]
    # PostgreSQL sum(bigint) is numeric; cents are integral and serialize as int.
    state = dict(cash=cash, version=version, rows=rows, spent=int(spent), shares=shares)
    verify_race(responses, state)
    proof.say("protected-shared-cash-race", {"responses": responses, "state": state})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--paced", action="store_true")
    args = parser.parse_args()
    run_dir = args.run_dir.resolve()
    require(not run_dir.is_relative_to(ROOT), "Run folder must be outside checkout")
    run_dir.mkdir(parents=True, exist_ok=False)
    with ExitStack() as stack:
        demo = Rehearsal(run_dir / "workflow")
        demo.env.update(CLEARFOLIO_PRICE_FIXTURE="prices-demo-v2", PRICE_PROVIDER_FIXTURE="prices-demo-v2",
                        CLEARFOLIO_PROVIDER_TIMEOUT="0.25", CLEARFOLIO_WORKER_IDLE_TIMEOUT="10")
        recovery = Rehearsal(run_dir / "recovery")
        stack.enter_context(demo.prebuilt_stack())
        stack.enter_context(recovery.prebuilt_stack())
        started = time.monotonic()
        timings = []
        def cue(offset, text):
            if args.paced:
                while time.monotonic() - started < offset:
                    time.sleep(max(0, min(1, offset - (time.monotonic() - started))))
            elapsed = round(time.monotonic() - started, 3)
            timings.append({"cue": text, "elapsedSeconds": elapsed})
            print(f"\n[{elapsed:.3f}s] {text}", flush=True)
        with Recording(run_dir / "session.cast"):
            cue(0, "Three slides: product/roles, architecture, cost of a usable snapshot")
            cue(80, "Workflow: QUEUED, READY, history, review, author Apply and replay")
            workflow(demo)
            cue(200, "Fresh drafts: recover transient 503 and timeout; persistent capture failure voids")
            failures(demo)
            cue(270, "Shared CAD100: two independent CAD80 trades race")
            race(demo)
            cue(330, "Worker SIGKILL after provider capture; same intent, same key, one charge")
            with Recording(run_dir / "capture.cast"):
                run_capture(recovery)
                evidence = [json.loads(line) for line in (recovery.run_dir / "evidence.jsonl").read_text().splitlines()]
                for row in evidence:
                    print(json.dumps({"checkpoint": row["checkpoint"], "status": row["state"]["status"],
                                      "resultCount": row["state"]["result_count"],
                                      "outbox": row["state"]["job_status"],
                                      "chargeCount": row["provider"]["chargeCount"],
                                      "providerInstance": row["provider"]["providerInstance"]}), flush=True)
            cue(390, "Limits: provider memory is volatile; crash rollbacks do not consume budgets")
            cue(420, "Individual defense reserve: explain code, perform the prepared change and focused check")
            cue(600, "End of ten-minute slot")
        elapsed = round(time.monotonic() - started, 3)
        reserve = verify_timing(timings, elapsed) if args.paced else 0
        summary = {"paced": args.paced, "elapsedSeconds": elapsed, "timings": timings,
                   "acceptanceGroupsPassed": 7, "skipped": 0,
                   "defenseReserveSeconds": reserve,
                   "scope": "Measured terminal rehearsal; no human speech or live defense claimed"}
        (run_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"PASS: 7 live groups, 0 skipped; disposable projects stopped; evidence: {run_dir}")


if __name__ == "__main__":
    main()

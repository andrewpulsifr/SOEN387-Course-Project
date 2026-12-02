"""Run individual live cues without rebuilding or restarting the main project."""

import argparse
import json
from pathlib import Path
import re
import subprocess

from rehearse import Rehearsal, require
from scripts import run_worker_recovery as recovery

ROOT = Path(__file__).resolve().parents[3]

def demo_worker(project):
    if re.fullmatch(r"clearfolio-demo-[a-z0-9][a-z0-9-]*", project) is None:
        raise SystemExit("Use a named disposable clearfolio-demo-* project.")
    result = subprocess.check_output(
        ["docker", "ps", "--all", "--quiet",
         "--filter", f"label=com.docker.compose.project={project}",
         "--filter", "label=com.docker.compose.service=worker"],
        text=True,
    ).split()
    if len(result) != 1:
        raise SystemExit(f"Expected one worker container in {project}; found {len(result)}")
    return result[0]


def snapshot_503(package, run_dir):
    package = package.resolve()
    run_dir = run_dir.resolve()
    require(not package.is_relative_to(ROOT), "Use an extracted submission outside the checkout")
    require(not run_dir.is_relative_to(ROOT), "Evidence must stay outside the checkout")
    require((package / "compose.yaml").is_file() and (package / ".env.example").is_file(),
            "Use the extracted clearfolio directory from the submission")
    recovery.REPO = package
    proof = Rehearsal(run_dir)
    proof.env.update(CLEARFOLIO_PRICE_FIXTURE="prices-demo-v2",
                     PRICE_PROVIDER_FIXTURE="prices-demo-v2",
                     CLEARFOLIO_PROVIDER_TIMEOUT="2", CLEARFOLIO_WORKER_IDLE_TIMEOUT="10")
    with proof.prebuilt_stack():
        assets = proof.assets()
        proposal = proof.draft()
        accepted = proof.enqueue(proposal)
        proof.arm("snapshot", "503")
        queued = proof.http(accepted[1]["statusUrl"])[1]
        require(queued["status"] == "QUEUED", "Expected staged work to be QUEUED")
        proof.say("staged", {"project": proof.project, "scenarioId": proof.scenario,
                             "status": "QUEUED", "fault": "one snapshot 503"})
        input("Ready for the live failure cue. Press Return to start the worker. ")
        proof.compose("up", "-d", "--no-build", "--pull", "never", "worker")
        result = proof.terminal(accepted)
        job, hold = proof.state(), proof.hold()
        statuses = []
        logs = proof.compose("logs", "--no-color", "--no-log-prefix", "worker")
        for line in logs.splitlines():
            if not line.startswith("{"):
                continue
            event = json.loads(line)
            if (event.get("event") == "provider.call" and event.get("operation") == "snapshots"
                    and event.get("scenarioId") == proof.scenario):
                statuses.append(event["status"])
        require(statuses == [503, 200], "Expected one snapshot 503 followed by HTTP 200")
        require(result["status"] == "READY" and job["attempts"] == 2
                and hold["status"] == "CAPTURED" and hold["chargeCount"] == 1
                and proof.assets() == assets,
                "Expected READY on attempt 2 with one capture charge and unchanged assets")
        proof.say("recovered", {"scenarioId": proof.scenario, "status": result["status"],
                                "snapshotHttpStatuses": statuses,
                                "processingAttempts": job["attempts"], "chargeCount": hold["chargeCount"],
                                "assetsUnchanged": True})
    print(f"Disposable project stopped. Evidence in {run_dir}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cues = parser.add_subparsers(dest="cue", required=True)
    for cue in ("pause-worker", "resume-worker"):
        command = cues.add_parser(cue)
        command.add_argument("project")
    fault = cues.add_parser("snapshot-503")
    fault.add_argument("--package", type=Path, required=True)
    fault.add_argument("--run-dir", type=Path, required=True)
    args = parser.parse_args()

    if args.cue == "snapshot-503":
        snapshot_503(args.package, args.run_dir)
    else:
        worker = demo_worker(args.project)
        action = "stop" if args.cue == "pause-worker" else "start"
        subprocess.run(["docker", action, worker], check=True)
        print(f"{args.project}: worker {action} complete")


if __name__ == "__main__":
    main()

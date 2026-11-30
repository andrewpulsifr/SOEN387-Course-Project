"""Atomic, keyed usage holds owned by the mock provider process."""

from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from threading import Lock
import time


@dataclass
class Hold:
    expires_at: float
    status: str = "HELD"


class MeteredPrices:
    def __init__(self, *, fixture, plan_units, hold_seconds, clock=time.time):
        if fixture not in {"prices-v1", "prices-demo-v2"}:
            raise ValueError("Unsupported provider fixture")
        self.fixture = json.loads((Path(__file__).with_name("fixtures") / f"{fixture}.json").read_text())
        self.plan_units = plan_units
        self.hold_seconds = hold_seconds
        self.clock = clock
        self.holds = {}
        self.outcomes = {}
        self.lock = Lock()

    @staticmethod
    def valid_request(operation, key, body):
        prefix = {"snapshot": "scenario", "capture": "capture", "void": "void"}[operation]
        if not isinstance(key, str) or not re.fullmatch(prefix + r"-[1-9][0-9]{0,18}", key):
            return False
        if operation == "snapshot":
            return isinstance(body, dict) and body == {}
        return body == {"snapshotKey": "scenario-" + key.split("-", 1)[1]}

    def _expire(self):
        now = self.clock()
        for hold in self.holds.values():
            if hold.status == "HELD" and now >= hold.expires_at:
                hold.status = "EXPIRED"

    def execute(self, operation, key, body):
        if not self.valid_request(operation, key, body):
            return 400, {"error": "INVALID_REQUEST"}
        with self.lock:
            self._expire()
            if key not in self.outcomes:
                self.outcomes[key] = self._apply(operation, key, body)
            return deepcopy(self.outcomes[key])

    def _apply(self, operation, key, body):
        if operation == "snapshot":
            used = sum(hold.status in {"HELD", "CAPTURED"} for hold in self.holds.values())
            if used >= self.plan_units:
                return 402, {"error": "PLAN_EXHAUSTED"}
            hold = Hold(self.clock() + self.hold_seconds)
            self.holds[key] = hold
            return 200, {
                "snapshotKey": key, "status": "HELD",
                "expiresAt": datetime.fromtimestamp(hold.expires_at, timezone.utc).isoformat(),
                "fixture": self.fixture,
            }
        snapshot_key = body["snapshotKey"]
        hold = self.holds.get(snapshot_key)
        if hold is None:
            if operation == "capture":
                return 404, {"error": "NOT_FOUND"}
            return 200, {"snapshotKey": snapshot_key, "status": "ABSENT"}
        if operation == "capture" and hold.status in {"VOIDED", "EXPIRED"}:
            return 409, {"error": "HOLD_" + hold.status}
        if hold.status == "HELD":
            hold.status = "CAPTURED" if operation == "capture" else "VOIDED"
        return 200, {"snapshotKey": snapshot_key, "status": hold.status}

    def inspect(self, key):
        with self.lock:
            self._expire()
            hold = self.holds.get(key)
            if hold is None:
                return 404, {"error": "NOT_FOUND"}
            capture = self.outcomes.get("capture-" + key.removeprefix("scenario-"))
            return 200, {
                "snapshotKey": key, "status": hold.status,
                "captureOutcome": deepcopy(capture[1]) if capture else None,
            }

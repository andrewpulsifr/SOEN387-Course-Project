"""Atomic, keyed usage holds owned by the mock provider process."""

from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from threading import Lock
import time
from uuid import uuid4

from price_provider.controls import parse_control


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
        self.instance = uuid4().hex
        self.holds = {}
        self.outcomes = {}
        self.controls = []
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
        result, _ = self.controlled_execute(operation, key, body)
        return result

    def arm(self, body):
        control = parse_control(body)
        if control is None:
            return 400, {"error": "INVALID_REQUEST"}
        with self.lock:
            self.controls.append(control)
        return 200, {"armed": True}

    def _take_control(self, operation, key):
        for control in self.controls:
            if control.matches(operation, key):
                control.remaining -= 1
                if control.remaining == 0:
                    self.controls.remove(control)
                return control
        return None

    def controlled_execute(self, operation, key, body):
        """Commit the effect and return its response delay, outside the lock."""
        if not self.valid_request(operation, key, body):
            return (400, {"error": "INVALID_REQUEST"}), 0
        with self.lock:
            self._expire()
            control = self._take_control(operation, key)
            if control and control.mode == "503":
                return (503, {"error": "UNAVAILABLE"}), 0
            if key not in self.outcomes:
                result = self._apply(operation, key, body)
                if control and operation == "snapshot" and result[0] == 200:
                    # Copy before corrupting: the provider's immutable fixture
                    # and snapshots for other keys must remain normal.
                    result = deepcopy(result)
                    if control.mode == "malformed":
                        result[1]["fixture"].pop("securities")
                    elif control.mode == "misaligned":
                        first = next(iter(result[1]["fixture"]["securities"].values()))
                        first.pop(len(first) // 2)
                self.outcomes[key] = result
            delay = control.delay if control else 0
            return deepcopy(self.outcomes[key]), delay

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
        if not self.valid_request("snapshot", key, {}):
            return 400, {"error": "INVALID_REQUEST"}
        with self.lock:
            hold = self.holds.get(key)
            capture_key = "capture-" + key.removeprefix("scenario-")
            capture = self.outcomes.get(capture_key)
            status = hold.status if hold else "MISSING"
            # Read expiry by rule without changing the hold, outcomes or controls.
            if hold and status == "HELD" and self.clock() >= hold.expires_at:
                status = "EXPIRED"
            evidence = {
                "snapshotKey": key, "captureKey": capture_key, "status": status,
                "providerInstance": self.instance,
                "chargeCount": int(status == "CAPTURED"),
                "captureOutcome": deepcopy(capture[1]) if capture else None,
            }
            if hold is None:
                return 404, {"error": "NOT_FOUND", **evidence}
            return 200, evidence

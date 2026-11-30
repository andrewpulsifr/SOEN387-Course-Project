"""Validated, counted provider faults; used only by the provider's service."""

from dataclasses import dataclass
import math
import re


@dataclass
class Fault:
    mode: str
    remaining: int
    key: str | None = None
    operation: str | None = None
    delay: float = 0

    def matches(self, operation, key):
        return ((self.key is None or self.key == key)
                and (self.operation is None or self.operation == operation)
                and (self.mode not in {"malformed", "misaligned"} or operation == "snapshot"))


def parse_control(body):
    """Return a fault only after validating the entire request; mutate nothing."""
    if not isinstance(body, dict) or set(body) - {"mode", "times", "key", "operation", "delay"}:
        return None
    mode, times = body.get("mode"), body.get("times")
    if not isinstance(mode, str) or mode not in {"503", "timeout", "delay", "misaligned", "malformed"}:
        return None
    if type(times) is not int or not 1 <= times <= 1000:
        return None
    operation = body.get("operation")
    if "operation" in body and (not isinstance(operation, str) or operation not in {"snapshot", "capture", "void"}):
        return None
    key = body.get("key")
    if "key" in body:
        if not isinstance(key, str) or not re.fullmatch(r"(?:scenario|capture|void)-[1-9][0-9]{0,18}", key):
            return None
        key_operation = {"scenario": "snapshot", "capture": "capture", "void": "void"}[key.split("-", 1)[0]]
        if operation is not None and operation != key_operation:
            return None
        if mode in {"misaligned", "malformed"} and key_operation != "snapshot":
            return None
    if mode in {"misaligned", "malformed"} and operation not in {None, "snapshot"}:
        return None
    delay = body.get("delay", 3 if mode == "timeout" else 0)
    if mode in {"timeout", "delay"}:
        if (type(delay) not in {int, float} or not 0 < delay <= 30 or not math.isfinite(delay)):
            return None
    elif "delay" in body:
        return None
    return Fault(mode, times, key, operation, delay)

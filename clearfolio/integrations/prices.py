"""Bounded HTTP calls and wire validation for the metered price provider."""

from datetime import date, datetime, timezone
from http.client import HTTPException
import json
import logging
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from clearfolio.analysis import AnalysisInvalid
from clearfolio.fixture import price_to_cents
from service_logging import current_request_id, emit


class ProviderFailure(Exception):
    def __init__(self, reason, *, retryable=False):
        self.reason, self.retryable = reason, retryable
        super().__init__(reason)


def require(condition):
    if not condition:
        raise ValueError("Invalid provider shape")


def parse_snapshot(body, scenario_id):
    try:
        require(isinstance(body, dict))
        require(body["snapshotKey"] == f"scenario-{scenario_id}" and body["status"] == "HELD")
        expires = datetime.fromisoformat(body["expiresAt"])
        require(expires.tzinfo is not None)
        fixture = body["fixture"]
        require(fixture["currency"] == "CAD" and isinstance(fixture["version"], str))
        require(isinstance(fixture["securities"], dict) and fixture["securities"])
        for security, rows in fixture["securities"].items():
            require(isinstance(security, str) and security and isinstance(rows, list))
            for row in rows:
                require(isinstance(row, dict) and isinstance(row["date"], str))
                require(date.fromisoformat(row["date"]).isoformat() == row["date"])
                price_to_cents(row["priceCad"])
    except (KeyError, TypeError, ValueError, OverflowError):
        raise AnalysisInvalid("INVALID_PROVIDER_DATA") from None
    return body


class PriceProvider:
    def __init__(self, url, api_key, *, timeout=2):
        self.url, self.api_key, self.timeout = url.rstrip("/"), api_key, timeout

    def _post(self, operation, prefix, scenario_id):
        body = {} if operation == "snapshots" else {"snapshotKey": f"scenario-{scenario_id}"}
        request = Request(self.url + "/" + operation, data=json.dumps(body).encode(), headers={
            "Content-Type": "application/json", "X-Api-Key": self.api_key,
            "Idempotency-Key": f"{prefix}-{scenario_id}",
        })
        correlation = current_request_id()
        if correlation:
            request.add_header("X-Request-ID", correlation)
        started = time.perf_counter()
        status = "unavailable"
        try:
            with urlopen(request, timeout=self.timeout) as response:
                status = response.status
                # One small immutable fixture; reject unbounded or malformed responses.
                payload = response.read(256 * 1024 + 1)
                if len(payload) > 256 * 1024:
                    raise AnalysisInvalid("INVALID_PROVIDER_DATA")
                return json.loads(payload)
        except HTTPError as exc:
            status = exc.code
            reason = "PROVIDER_DECLINED" if exc.code == 402 else "PROVIDER_REJECTED"
            if exc.code in {500, 502, 503, 504}:
                reason = "PROVIDER_UNAVAILABLE"
            if exc.code == 409:
                try:
                    if json.load(exc).get("error") == "HOLD_EXPIRED":
                        reason = "HOLD_EXPIRED"
                except (ValueError, AttributeError):
                    pass
            exc.close()
            raise ProviderFailure(reason, retryable=exc.code in {500, 502, 503, 504}) from None
        except (URLError, TimeoutError, ConnectionError, OSError, HTTPException):
            raise ProviderFailure("PROVIDER_UNAVAILABLE", retryable=True) from None
        except (ValueError, UnicodeError, RecursionError):
            raise AnalysisInvalid("INVALID_PROVIDER_DATA") from None
        finally:
            emit(logging.getLogger("clearfolio.worker"), "provider.call", operation=operation,
                 status=status, durationMs=round((time.perf_counter() - started) * 1000, 3))

    def snapshot(self, scenario_id):
        body = parse_snapshot(self._post("snapshots", "scenario", scenario_id), scenario_id)
        if datetime.fromisoformat(body["expiresAt"]) <= datetime.now(timezone.utc):
            raise ProviderFailure("HOLD_EXPIRED")
        return body["fixture"]

    def _transition(self, operation, prefix, scenario_id):
        body = self._post(operation, prefix, scenario_id)
        if (not isinstance(body, dict) or body.get("snapshotKey") != f"scenario-{scenario_id}"
                or not isinstance(body.get("status"), str)
                or body.get("status") not in {"CAPTURED", "VOIDED", "EXPIRED", "ABSENT"}):
            raise AnalysisInvalid("INVALID_PROVIDER_DATA")
        return body["status"]

    def capture(self, scenario_id):
        return self._transition("captures", "capture", scenario_id)

    def void(self, scenario_id):
        return self._transition("voids", "void", scenario_id)

"""Read-only provider evidence with its own credential and no redirect forwarding."""

from http.client import HTTPException
import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class ProviderInspection:
    def __init__(self, url, credential):
        origin = urlsplit(url)
        if (origin.scheme not in {"http", "https"} or not origin.hostname
                or origin.username or origin.password or origin.query or origin.fragment
                or origin.path not in {"", "/"}):
            raise ValueError("Provider inspection requires an HTTP origin")
        if (not isinstance(credential, str) or not credential.strip()
                or not credential.isascii() or not credential.isprintable()):
            # urllib's invalid-header errors can include the credential itself.
            raise ValueError("Provider inspection credential must be nonempty printable ASCII")
        self.url, self.credential = url.rstrip("/"), credential

    def inspect(self, scenario_id):
        request = Request(f"{self.url}/holds/scenario-{scenario_id}",
                          headers={"X-Inspection-Key": self.credential})
        try:
            try:
                response = build_opener(NoRedirect()).open(request, timeout=3)
            except HTTPError as error:
                response = error
            with response:
                if response.status not in {200, 404}:
                    raise ValueError("Provider inspection rejected; no finding recorded")
                payload = response.read(4097)
                if len(payload) > 4096:
                    raise ValueError("Invalid inspection evidence")
                body = json.loads(payload)
                return validate_evidence(body, scenario_id, response.status)
        except (URLError, OSError, HTTPException):
            raise ValueError("Provider inspection unavailable; no finding recorded") from None
        except (KeyError, TypeError, UnicodeError, RecursionError, json.JSONDecodeError):
            raise ValueError("Invalid inspection evidence") from None


def validate_evidence(body, scenario_id, http_status):
    snapshot, capture = f"scenario-{scenario_id}", f"capture-{scenario_id}"
    if not isinstance(body, dict):
        raise ValueError("Invalid inspection evidence")
    state, count, outcome = body["status"], body["chargeCount"], body["captureOutcome"]
    allowed = {"snapshotKey", "captureKey", "status", "chargeCount", "captureOutcome", "providerInstance"}
    if http_status == 404:
        allowed.add("error")
    if (set(body) != allowed or body["snapshotKey"] != snapshot or body["captureKey"] != capture
            or not isinstance(body["providerInstance"], str)
            or not re.fullmatch(r"[0-9a-f]{32}", body["providerInstance"])
            or type(count) is not int or count != int(state == "CAPTURED")
            or state not in {"HELD", "CAPTURED", "VOIDED", "EXPIRED", "MISSING"}
            or (http_status == 404) != (state == "MISSING")
            or (http_status == 404 and body["error"] != "NOT_FOUND")):
        raise ValueError("Invalid inspection evidence")
    captured = {"snapshotKey": snapshot, "status": "CAPTURED"}
    errors = [{"error": error} for error in ("NOT_FOUND", "HOLD_VOIDED", "HOLD_EXPIRED")]
    if ((state == "CAPTURED" and outcome != captured)
            or (state != "CAPTURED" and outcome is not None and outcome not in errors)):
        raise ValueError("Invalid inspection evidence")
    return body

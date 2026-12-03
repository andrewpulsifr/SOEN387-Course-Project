"""HTTP-seam tests for the Flask skeleton (ticket #3).

Course: Ch. 5 §5.3 (the interface is a translator and owns the error-catalog
table), Ch. 11 (liveness checks nothing external), Ch. 3 §3.6 / Ch. 2 (errors
are part of the contract). Every response is validated with the contract
helper.
"""

import io
import json
import logging
import re

import pytest
from flask import abort, request

from clearfolio.app import create_app
from clearfolio.routes.request_log import REQUEST_LOGGER
from contract import validate_response
from price_provider.app import create_app as create_provider

INTERNAL_DETAIL = "boom-detail in /srv/clearfolio/secret_module.py"

# Fragments that would reveal internals if an error body echoed them.
LEAK_MARKERS = [
    "Traceback", ".py", 'File "', "/srv/", "boom-detail",
    "RuntimeError", "Exception", "BadRequest", "NotFound", "MethodNotAllowed",
    "UnsupportedMediaType", "RequestEntityTooLarge", "JSONDecodeError", "werkzeug",
]


@pytest.fixture
def app():
    app = create_app({"MAX_CONTENT_LENGTH": 1024})

    # Test-only routes: a POST that parses JSON the way every POST route will,
    # and a route that fails with an unhandled exception.
    @app.post("/test/echo")
    def echo():
        return {"received": request.get_json()}, 200

    @app.get("/test/explode")
    def explode():
        raise RuntimeError(INTERNAL_DETAIL)

    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.mark.dod5
def test_health_live_returns_200_matching_contract(client):
    response = client.get("/health/live")
    assert response.status_code == 200
    validate_response("get", "/health/live", 200, response.get_json())


@pytest.mark.dod8
@pytest.mark.parametrize("raised,status,code", [
    (401, 401, "UNAUTHORIZED"),
    (403, 403, "FORBIDDEN"),
    (408, 400, "INVALID_REQUEST"),
    (429, 400, "INVALID_REQUEST"),
    (501, 500, "INTERNAL_ERROR"),
    (503, 503, "SERVICE_UNAVAILABLE"),
])
def test_any_other_framework_error_maps_to_a_catalog_code(raised, status, code):
    app = create_app()

    @app.get("/test/abort")
    def fail():
        abort(raised)

    assert_error(app.test_client().get("/test/abort"), status, code)


# Unknown routes and test-only routes have no contract entry of their own, so
# the tests below validate their error bodies against an operation that
# declares the same status; each shared error response is the plain
# {code, message} schema.
def assert_error(response, status, code):
    """The body is the contract's envelope and leaks nothing internal."""
    assert response.status_code == status
    assert response.mimetype == "application/json"
    body = response.get_json()
    assert body["code"] == code
    text = response.get_data(as_text=True)
    for marker in LEAK_MARKERS:
        assert marker not in text, marker
    return body


@pytest.mark.dod8
def test_unknown_route_is_404_not_found(client):
    body = assert_error(client.get("/no/such/route"), 404, "NOT_FOUND")
    validate_response("get", "/groups/{g}/portfolio", 404, body)


@pytest.mark.dod8
def test_malformed_json_on_post_is_400_invalid_request(client):
    response = client.post("/test/echo", data="{not json", content_type="application/json")
    body = assert_error(response, 400, "INVALID_REQUEST")
    validate_response("post", "/groups/{g}/proposals", 400, body)


@pytest.mark.dod8
def test_unhandled_exception_is_500_internal_error_without_stack_trace(client):
    body = assert_error(client.get("/test/explode"), 500, "INTERNAL_ERROR")
    validate_response("post", "/groups/{g}/proposals", 500, body)


@pytest.mark.dod8
def test_wrong_method_is_404_not_found(client):
    body = assert_error(client.post("/health/live"), 404, "NOT_FOUND")
    validate_response("get", "/groups/{g}/portfolio", 404, body)


@pytest.mark.dod8
def test_body_over_size_limit_is_400_invalid_request(client):
    payload = '{"pad": "' + "x" * 2048 + '"}'
    response = client.post("/test/echo", data=payload, content_type="application/json")
    body = assert_error(response, 400, "INVALID_REQUEST")
    validate_response("post", "/groups/{g}/proposals", 400, body)


@pytest.mark.dod8
def test_non_json_content_type_on_post_is_400_invalid_request(client):
    response = client.post("/test/echo", data='{"a": 1}', content_type="text/plain")
    body = assert_error(response, 400, "INVALID_REQUEST")
    validate_response("post", "/groups/{g}/proposals", 400, body)


@pytest.mark.dod8
def test_debug_is_off_by_default():
    app = create_app()
    assert app.debug is False
    assert app.config["DEBUG"] is False


def test_debug_is_on_only_when_explicitly_configured(monkeypatch):
    assert create_app({"DEBUG": True}).debug is True
    monkeypatch.setenv("CLEARFOLIO_DEBUG", "1")
    assert create_app().debug is True
    monkeypatch.setenv("CLEARFOLIO_DEBUG", "true-ish")
    assert create_app().debug is False


@pytest.mark.dod8
def test_debug_on_still_returns_the_envelope_without_stack_trace():
    app = create_app({"DEBUG": True})

    @app.get("/test/explode")
    def explode():
        raise RuntimeError(INTERNAL_DETAIL)

    assert_error(app.test_client().get("/test/explode"), 500, "INTERNAL_ERROR")


@pytest.fixture
def log_lines():
    """Capture what the request logger writes, one entry per line."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    loggers = [logging.getLogger(name) for name in (REQUEST_LOGGER, "price_provider.request")]
    for logger in loggers:
        logger.addHandler(handler)
    try:
        yield lambda: [line for line in stream.getvalue().splitlines() if line]
    finally:
        for logger in loggers:
            logger.removeHandler(handler)


TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1MSJ9.c2lnbmF0dXJl"


def test_every_response_has_a_request_id_logged_on_exactly_one_json_line(client, log_lines):
    responses = [
        client.post("/test/echo", json={}, headers={"Authorization": f"Bearer {TOKEN}"}),
        client.get("/no/such/route", headers={"Authorization": f"Bearer {TOKEN}"}),
        client.post("/test/echo", data="{bad", content_type="application/json",
                    headers={"Authorization": f"Bearer {TOKEN}"}),
        client.get("/test/explode"),
        client.post("/health/live"),
    ]
    lines = log_lines()
    assert len(lines) == len(responses)
    entries = [json.loads(line.split(" ", 1)[1]) for line in lines]
    ids = [r.headers.get("X-Request-ID") for r in responses]
    assert all(ids) and len(set(ids)) == len(ids)
    for request_id, response in zip(ids, responses):
        matching = [e for e in entries if e["requestId"] == request_id]
        assert len(matching) == 1
        assert matching[0]["status"] == response.status_code
    output = "\n".join(lines)
    assert TOKEN not in output
    assert "Bearer" not in output
    assert "Authorization" not in output


def test_incoming_request_id_is_echoed_and_unsafe_one_replaced(client):
    response = client.get("/health/live", headers={"X-Request-ID": "abc-123"})
    assert response.headers["X-Request-ID"] == "abc-123"
    for unsafe in ['bad id "quoted"', "x" * 65]:
        response = client.get("/health/live", headers={"X-Request-ID": unsafe})
        assert response.headers["X-Request-ID"] != unsafe
        assert re.fullmatch(r"[A-Za-z0-9-]{1,64}", response.headers["X-Request-ID"])


def test_query_string_is_not_logged(client, log_lines):
    client.post(f"/test/echo?access_token={TOKEN}", json={})
    [line] = log_lines()
    assert TOKEN not in line
    assert json.loads(line.split(" ", 1)[1])["path"] == "/test/echo"


@pytest.mark.parametrize("show_probes", [False, True], ids=["default", "DEBUG"])
def test_api_and_provider_health_log_severity(monkeypatch, log_lines, show_probes):
    if show_probes:
        monkeypatch.setenv("CLEARFOLIO_LOG_LEVEL", "DEBUG")
    else:
        monkeypatch.delenv("CLEARFOLIO_LOG_LEVEL", raising=False)
    api = create_app().test_client()
    provider = create_provider({"API_KEY": "plan", "INSPECTION_KEY": "inspect",
                                "CONTROL_ENABLED": False}).test_client()
    monkeypatch.setattr("clearfolio.routes.health.is_ready", lambda _: True)
    probes = [
        (api.get("/health/live"), "/health/live", 200),
        (api.get("/health/ready"), "/health/ready", 200),
        (provider.get("/health"), "/health", 200),
    ]
    monkeypatch.setattr("clearfolio.routes.health.is_ready", lambda _: False)
    ordinary = [
        (api.get("/health/ready", headers={"X-Request-ID": "failed-readiness"}), "/health/ready", 503),
        (api.get("/docs"), "/docs", 200),
        (api.post("/health/live"), "<unmatched>", 404),
        (provider.post("/snapshots"), "/snapshots", 401),
        (provider.get("/unknown"), "<unmatched>", 404),
    ]
    lines = log_lines()
    assert len(lines) == len(ordinary) + (len(probes) if show_probes else 0)
    by_id = {}
    for line in lines:
        level, payload = line.split(" ", 1)
        event = json.loads(payload)
        by_id[event["requestId"]] = (level, event)
    for expected_level, responses in (("INFO", ordinary), ("DEBUG" if show_probes else None, probes)):
        for response, path, status in responses:
            assert response.status_code == status
            correlation = response.headers["X-Request-ID"]
            if expected_level is None:
                assert correlation not in by_id
                continue
            level, event = by_id[correlation]
            assert level == expected_level
            assert event == {
                "event": "http.request", "requestId": correlation,
                "method": response.request.method, "path": path,
                "status": status, "durationMs": event["durationMs"],
            }
            assert event["durationMs"] >= 0


def test_valid_json_post_still_reaches_the_route(client):
    response = client.post("/test/echo", json={"a": 1})
    assert response.status_code == 200
    assert response.get_json() == {"received": {"a": 1}}

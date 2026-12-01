"""Tests for the OpenAPI contract file and the contract-test helper.

Course: Ch. 2 §2.6-2.8 (contract first, errors are part of the contract,
conformance with Draft202012Validator) and Ch. 3 §3.6 (Idempotency-Key header).
"""

import pytest
from jsonschema import Draft202012Validator, ValidationError

from contract import load_contract, schema_for, validate_response

GROUP_OPERATIONS = [
    ("get", "/groups/{g}/proposals", "200"),
    ("post", "/groups/{g}/proposals", "201"),
    ("get", "/groups/{g}/portfolio", "200"),
    ("get", "/groups/{g}/portfolio/history", "200"),
    ("get", "/groups/{g}/proposals/{p}", "200"),
    ("post", "/groups/{g}/proposals/{p}/scenarios", "202"),
    ("get", "/groups/{g}/scenarios/{s}", "200"),
    ("post", "/groups/{g}/proposals/{p}/commit", "201"),
    ("post", "/groups/{g}/proposals/{p}/reviews", "200"),
    ("get", "/groups/{g}/proposals/{p}/revisions", "200"),
    ("get", "/groups/{g}/proposals/{p}/receipt", "200"),
    ("post", "/groups/{g}/proposals/{p}/revisions", "200"),
]

# Spec #1 error catalog: status -> codes.
CATALOG = {
    "400": {"INVALID_REQUEST"},
    "401": {"UNAUTHORIZED"},
    "403": {"FORBIDDEN"},
    "404": {"NOT_FOUND"},
    "409": {
        "PROPOSAL_ALREADY_COMMITTED",
        "PROPOSAL_AUTHOR_UNKNOWN",
        "CHANGES_REQUESTED",
        "APPROVAL_REQUIRED",
        "STALE_PORTFOLIO",
        "SCENARIO_MISMATCH",
        "SCENARIO_NOT_READY",
        "STALE_SCENARIO",
        "INSUFFICIENT_CASH",
        "INSUFFICIENT_SHARES",
        "IDEMPOTENCY_KEY_REUSED",
        "REVISION_REQUIRED",
        "STALE_REVISION",
    },
    "422": {"INVALID_TRADE"},
    "500": {"INTERNAL_ERROR"},
    "503": {"NOT_READY", "SERVICE_UNAVAILABLE"},
}

# Which operation may return which error codes (spec #1, accepted design §2).
EXPECTED_ERRORS = {
    ("get", "/groups/{g}/portfolio/history"): {
        "401": {"UNAUTHORIZED"}, "404": {"NOT_FOUND"},
    },
    ("get", "/groups/{g}/proposals"): {
        "400": {"INVALID_REQUEST"}, "401": {"UNAUTHORIZED"}, "404": {"NOT_FOUND"},
    },
    ("post", "/groups/{g}/proposals/{p}/reviews"): {
        "400": {"INVALID_REQUEST"}, "401": {"UNAUTHORIZED"},
        "403": {"FORBIDDEN"}, "404": {"NOT_FOUND"},
        "409": {"PROPOSAL_AUTHOR_UNKNOWN", "PROPOSAL_ALREADY_COMMITTED",
                "SCENARIO_NOT_READY", "IDEMPOTENCY_KEY_REUSED", "REVISION_REQUIRED", "STALE_REVISION"},
    },
    ("post", "/groups/{g}/proposals"): {
        "400": {"INVALID_REQUEST"},
        "401": {"UNAUTHORIZED"},
        "404": {"NOT_FOUND"},
        "409": {"IDEMPOTENCY_KEY_REUSED"},
        "422": {"INVALID_TRADE"},
    },
    ("get", "/groups/{g}/portfolio"): {
        "401": {"UNAUTHORIZED"},
        "404": {"NOT_FOUND"},
    },
    ("get", "/groups/{g}/proposals/{p}"): {
        "401": {"UNAUTHORIZED"},
        "404": {"NOT_FOUND"},
    },
    ("get", "/groups/{g}/proposals/{p}/revisions"): {
        "401": {"UNAUTHORIZED"}, "404": {"NOT_FOUND"},
    },
    ("get", "/groups/{g}/proposals/{p}/receipt"): {
        "401": {"UNAUTHORIZED"}, "404": {"NOT_FOUND"},
    },
    ("post", "/groups/{g}/proposals/{p}/revisions"): {
        "400": {"INVALID_REQUEST"}, "401": {"UNAUTHORIZED"}, "403": {"FORBIDDEN"},
        "404": {"NOT_FOUND"}, "422": {"INVALID_TRADE"},
        "409": {"PROPOSAL_ALREADY_COMMITTED", "PROPOSAL_AUTHOR_UNKNOWN", "STALE_REVISION",
                "IDEMPOTENCY_KEY_REUSED"},
    },
    ("post", "/groups/{g}/proposals/{p}/scenarios"): {
        "400": {"INVALID_REQUEST"},
        "401": {"UNAUTHORIZED"},
        "404": {"NOT_FOUND"},
        "409": {"PROPOSAL_ALREADY_COMMITTED", "PROPOSAL_AUTHOR_UNKNOWN",
                "INSUFFICIENT_CASH", "INSUFFICIENT_SHARES", "IDEMPOTENCY_KEY_REUSED",
                "REVISION_REQUIRED", "STALE_REVISION"},
    },
    ("get", "/groups/{g}/scenarios/{s}"): {
        "401": {"UNAUTHORIZED"},
        "404": {"NOT_FOUND"},
    },
    ("post", "/groups/{g}/proposals/{p}/commit"): {
        "400": {"INVALID_REQUEST"},
        "401": {"UNAUTHORIZED"},
        "403": {"FORBIDDEN"},
        "404": {"NOT_FOUND"},
        "409": CATALOG["409"],
        "422": {"INVALID_TRADE"},
    },
}
for _errors in EXPECTED_ERRORS.values():
    _errors["500"] = {"INTERNAL_ERROR"}
    _errors["503"] = {"SERVICE_UNAVAILABLE"}


def response_codes(method, path, status):
    """Error codes a response schema allows, read from its code enum/const."""
    schema = schema_for(method, path, status)
    codes = set()
    for part in schema.get("allOf", []):
        code = part.get("properties", {}).get("code", {})
        codes |= set(code.get("enum", [])) | ({code["const"]} if "const" in code else set())
    return codes


def operations():
    """Yield (path, method, operation) for every operation in the contract."""
    for path, item in load_contract()["paths"].items():
        for method, op in item.items():
            if method != "parameters":
                yield path, method, op


def resolve(node):
    """Follow a local $ref to its target."""
    if "$ref" not in node:
        return node
    target = load_contract()
    for part in node["$ref"].removeprefix("#/").split("/"):
        target = target[part]
    return target


def iter_schemas(node):
    """Yield every object under a 'schema' key or in components/schemas."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "schema" and isinstance(value, dict):
                yield value
            yield from iter_schemas(value)
    elif isinstance(node, list):
        for item in node:
            yield from iter_schemas(item)


# ---------- the file is a structurally valid OpenAPI 3.x document ----------


def test_contract_is_openapi_3_with_info_paths_components():
    spec = load_contract()
    assert str(spec["openapi"]).startswith("3.")
    assert spec["info"]["title"] and spec["info"]["version"]
    assert isinstance(spec["paths"], dict) and spec["paths"]
    assert isinstance(spec["components"]["schemas"], dict)


def test_every_operation_has_an_operation_id_and_described_responses():
    seen = set()
    for path, method, op in operations():
        assert method in {"get", "post", "put", "patch", "delete"}, (path, method)
        assert op["operationId"] not in seen
        seen.add(op["operationId"])
        for status, response in op["responses"].items():
            assert resolve(response)["description"], (path, method, status)


def test_every_path_parameter_is_declared():
    paths = load_contract()["paths"]
    for path, method, op in operations():
        names = {seg[1:-1] for seg in path.split("/") if seg.startswith("{")}
        params = [resolve(p) for p in paths[path].get("parameters", []) + op.get("parameters", [])]
        declared = {p["name"] for p in params if p["in"] == "path"}
        assert declared == names, (path, method)
        assert all(p["required"] for p in params if p["in"] == "path"), (path, method)


def test_every_schema_is_valid_json_schema_2020_12():
    spec = load_contract()
    schemas = list(spec["components"]["schemas"].values()) + list(iter_schemas(spec["paths"]))
    assert schemas
    for schema in schemas:
        Draft202012Validator.check_schema(schema)


def test_every_ref_resolves():
    def walk(node):
        if isinstance(node, dict):
            resolve(node)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(load_contract())


# ---------- the contract covers what spec #1 promises ----------


@pytest.mark.parametrize("method,path,status", GROUP_OPERATIONS)
def test_group_operation_is_defined_with_success_status_and_bearer(method, path, status):
    op = load_contract()["paths"][path][method]
    assert status in op["responses"]
    assert op["security"] == [{"bearerAuth": []}]


def test_health_endpoints_are_defined_without_auth():
    paths = load_contract()["paths"]
    live = paths["/health/live"]["get"]
    ready = paths["/health/ready"]["get"]
    assert "200" in live["responses"]
    assert set(ready["responses"]) >= {"200", "503"}
    assert response_codes("get", "/health/ready", "503") == {"NOT_READY"}
    assert live["security"] == [] and ready["security"] == []


def test_bearer_jwt_security_scheme():
    scheme = load_contract()["components"]["securitySchemes"]["bearerAuth"]
    assert scheme == {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}


def test_scenario_request_returns_202_with_location_and_status_url():
    response = load_contract()["paths"]["/groups/{g}/proposals/{p}/scenarios"]["post"]["responses"]["202"]
    assert "Location" in response["headers"]
    assert response["headers"]["Location"]["required"] is True
    validate_response("post", "/groups/{g}/proposals/{p}/scenarios", 202,
                      {"scenarioId": 7, "statusUrl": "/groups/1/scenarios/7"})


def test_scenario_status_enum_has_four_values():
    status = load_contract()["components"]["schemas"]["ScenarioStatus"]
    assert status["enum"] == ["QUEUED", "RUNNING", "READY", "FAILED"]


def test_commit_idempotency_key_pattern_is_exact():
    op = load_contract()["paths"]["/groups/{g}/proposals/{p}/commit"]["post"]
    [header] = [p for p in op["parameters"] if p["name"] == "Idempotency-Key"]
    assert header["in"] == "header" and header["required"] is True
    assert header["schema"]["pattern"] == "^[A-Za-z0-9_-]{1,128}$"


@pytest.mark.parametrize("method,path", list(EXPECTED_ERRORS))
def test_operation_declares_exactly_its_error_codes(method, path):
    op = load_contract()["paths"][path][method]
    errors = {s for s in op["responses"] if s[0] in "45"}
    assert errors == set(EXPECTED_ERRORS[(method, path)])
    for status, codes in EXPECTED_ERRORS[(method, path)].items():
        assert response_codes(method, path, status) == codes, status


def test_every_catalog_code_is_in_the_shared_error_schema_and_used():
    spec = load_contract()
    all_codes = set().union(*CATALOG.values())
    assert set(spec["components"]["schemas"]["Error"]["properties"]["code"]["enum"]) == all_codes
    used = {}
    for path, method, op in operations():
        for status in op["responses"]:
            if status[0] in "45":
                used.setdefault(status, set()).update(response_codes(method, path, status))
    assert used == CATALOG


def test_no_405_413_or_415_responses():
    for _, _, op in operations():
        assert not {"405", "413", "415"} & set(op["responses"])


# ---------- the helper ----------

PORTFOLIO = {
    "groupId": 1,
    "cashCad": "100.00",
    "version": 0,
    "holdings": [{"securityId": "A", "quantity": 1}],
}

READY_SCENARIO = {
    "scenarioId": 3,
    "proposalId": 2,
    "status": "READY",
    "portfolioVersion": 0,
    "valuationDate": "2026-03-31",
    "dateRange": {"start": "2026-01-01", "end": "2026-03-31"},
    "fixtureVersion": "prices-v1",
    "calculationVersion": "risk-v1",
    "observationCount": 60,
    "units": "daily decimal historical observations",
    "current": {
        "totalValueCad": "200.00",
        "cashCad": "100.00",
        "cashWeight": 0.5,
        "holdings": [{"securityId": "A", "quantity": 1, "valueCad": "100.00", "weight": 0.5}],
        "meanDailyReturn": 0.00227272727272727,
        "volatility": 0.0481300416630992,
    },
    "proposed": {
        "totalValueCad": "200.00",
        "cashCad": "0.00",
        "cashWeight": 0.0,
        "holdings": [
            {"securityId": "A", "quantity": 1, "valueCad": "100.00", "weight": 0.5},
            {"securityId": "B", "quantity": 1, "valueCad": "100.00", "weight": 0.5},
        ],
        "meanDailyReturn": 0.00505050505050505,
        "volatility": 0.00509312610191526,
    },
}

def history_point(day, current=100.0, proposed=100.0, current_vol=None, proposed_vol=None):
    return {"date": day,
            "current": {"growthIndex": current, "rollingVolatility": current_vol},
            "proposed": {"growthIndex": proposed, "rollingVolatility": proposed_vol}}


HISTORY = {
    "methodVersion": "fixed-weight-daily-rebalanced-v1",
    "weighting": "fixed valuation-date weights",
    "rebalancing": "daily",
    "positions": "fractional analytical",
    "costs": "none",
    "growthBase": 100,
    "growthUnits": "growth index",
    "volatilityUnits": "daily decimal",
    "rollingWindow": 20,
    "degreesOfFreedomAdjustment": 1,
    "points": [history_point("2026-09-01"),
               history_point("2026-09-02", 101.5, 99.0, 0.0, 0.012)],
}
READY_WITH_HISTORY = {**READY_SCENARIO, "history": HISTORY}


def with_point(**changes):
    point = history_point("2026-09-02")
    for side, values in changes.items():
        point[side] = {**point[side], **values}
    return {**READY_SCENARIO, "history": {**HISTORY, "points": [history_point("2026-09-01"), point]}}


PROPOSAL = {
    "proposalId": 2,
    "groupId": 1,
    "side": "BUY",
    "securityId": "B",
    "quantity": 1,
    "state": "DRAFT",
    "draftVersion": 0,
    "author": "g1-member",
    "scenarios": [],
    "latestScenario": None,
}


@pytest.mark.parametrize("method,path,status,body", [
    ("get", "/groups/{g}/portfolio", 200, PORTFOLIO),
    ("post", "/groups/{g}/proposals", 201, PROPOSAL),
    ("get", "/groups/{g}/proposals/{p}", 200, {
        **PROPOSAL,
        "scenarios": [{"scenarioId": 3, "status": "READY", "portfolioVersion": 0,
                       "statusUrl": "/groups/1/scenarios/3"}],
        "latestScenario": {"scenarioId": 3, "status": "READY", "portfolioVersion": 0,
                           "statusUrl": "/groups/1/scenarios/3"},
    }),
    # A historical READY result saved before #23 legitimately omits history.
    ("get", "/groups/{g}/scenarios/{s}", 200, READY_SCENARIO),
    ("get", "/groups/{g}/scenarios/{s}", 200, READY_WITH_HISTORY),
    ("get", "/groups/{g}/scenarios/{s}", 200,
     {**READY_SCENARIO, "status": "QUEUED", "current": None, "proposed": None}),
    ("post", "/groups/{g}/proposals/{p}/commit", 201, {
        "transactionId": 5, "proposalId": 2, "portfolioVersion": 1,
        "cashCad": "0.00", "holdings": PORTFOLIO["holdings"],
    }),
    ("post", "/groups/{g}/proposals/{p}/commit", 409,
     {"code": "STALE_PORTFOLIO", "message": "Refresh the portfolio and scenario", "currentVersion": 1}),
    ("post", "/groups/{g}/proposals/{p}/commit", 409,
     {"code": "IDEMPOTENCY_KEY_REUSED", "message": "Key used for a different request"}),
    ("get", "/health/live", 200, {"status": "live"}),
    ("get", "/health/ready", 200, {"status": "ready"}),
    ("get", "/health/ready", 503, {"code": "NOT_READY", "message": "Migrations pending"}),
    ("GET", "/groups/{g}/portfolio", "404", {"code": "NOT_FOUND", "message": "Not found"}),
])
def test_helper_accepts_valid_bodies(method, path, status, body):
    validate_response(method, path, status, body)


@pytest.mark.parametrize("method,path,status,body", [
    # missing required field
    ("get", "/groups/{g}/portfolio", 200, {k: v for k, v in PORTFOLIO.items() if k != "version"}),
    ("post", "/groups/{g}/proposals/{p}/commit", 409, {"code": "STALE_PORTFOLIO", "message": "stale"}),
    # wrong type
    ("get", "/groups/{g}/portfolio", 200, {**PORTFOLIO, "version": "0"}),
    ("post", "/groups/{g}/proposals/{p}/scenarios", 202, {"scenarioId": "7", "statusUrl": "/groups/1/scenarios/7"}),
    # extra currentVersion on a non-stale error
    ("post", "/groups/{g}/proposals/{p}/commit", 409,
     {"code": "PROPOSAL_ALREADY_COMMITTED", "message": "done", "currentVersion": 1}),
    ("get", "/groups/{g}/portfolio", 404, {"code": "NOT_FOUND", "message": "x", "currentVersion": 0}),
    # a code from another status
    ("get", "/groups/{g}/portfolio", 404, {"code": "FORBIDDEN", "message": "x"}),
    # READY scenario without results
    ("get", "/groups/{g}/scenarios/{s}", 200, {**READY_SCENARIO, "current": None}),
    # non-READY scenario carrying results
    ("get", "/groups/{g}/scenarios/{s}", 200, {**READY_SCENARIO, "status": "FAILED"}),
    # unknown property
    ("get", "/groups/{g}/portfolio", 200, {**PORTFOLIO, "debug": True}),
    # present-but-malformed history (#23) is invalid, unlike omission
    ("get", "/groups/{g}/scenarios/{s}", 200, {**READY_SCENARIO, "history": None}),
    ("get", "/groups/{g}/scenarios/{s}", 200, {**READY_SCENARIO, "history": {}}),
    ("get", "/groups/{g}/scenarios/{s}", 200,
     {**READY_SCENARIO, "history": {**HISTORY, "rollingWindow": 30}}),
    ("get", "/groups/{g}/scenarios/{s}", 200,
     {**READY_SCENARIO, "history": {**HISTORY, "methodVersion": "other"}}),
    ("get", "/groups/{g}/scenarios/{s}", 200,
     {**READY_SCENARIO, "history": {**HISTORY, "extra": 1}}),
    ("get", "/groups/{g}/scenarios/{s}", 200,
     {**READY_SCENARIO, "history": {**HISTORY, "points": HISTORY["points"][:1]}}),
    ("get", "/groups/{g}/scenarios/{s}", 200, with_point(current={"growthIndex": 0})),
    ("get", "/groups/{g}/scenarios/{s}", 200, with_point(proposed={"growthIndex": -1.0})),
    ("get", "/groups/{g}/scenarios/{s}", 200, with_point(current={"rollingVolatility": -0.1})),
    ("get", "/groups/{g}/scenarios/{s}", 200, with_point(proposed={"rollingVolatility": "0"})),
    ("get", "/groups/{g}/scenarios/{s}", 200, with_point(current={"growthIndex": None})),
    ("get", "/groups/{g}/scenarios/{s}", 200,
     {**READY_SCENARIO, "history": {**HISTORY, "points": [
         {**history_point("2026-09-01"), "date": "Sept 1"}, history_point("2026-09-02")]}}),
    ("get", "/groups/{g}/scenarios/{s}", 200,
     {**READY_SCENARIO, "history": {**HISTORY, "points": [
         {k: v for k, v in history_point("2026-09-01").items() if k != "proposed"},
         history_point("2026-09-02")]}}),
    # the first point is the base date: growth exactly 100, no rolling value yet
    ("get", "/groups/{g}/scenarios/{s}", 200,
     {**READY_SCENARIO, "history": {**HISTORY, "points": [
         history_point("2026-09-01", current=101.0), history_point("2026-09-02")]}}),
    ("get", "/groups/{g}/scenarios/{s}", 200,
     {**READY_SCENARIO, "history": {**HISTORY, "points": [
         history_point("2026-09-01", proposed_vol=0.0), history_point("2026-09-02")]}}),
    # history belongs only to READY results
    ("get", "/groups/{g}/scenarios/{s}", 200,
     {**READY_WITH_HISTORY, "status": "FAILED", "current": None, "proposed": None}),
])
def test_helper_rejects_invalid_bodies(method, path, status, body):
    with pytest.raises(ValidationError):
        validate_response(method, path, status, body)


def test_helper_fails_on_status_the_contract_does_not_declare():
    with pytest.raises(AssertionError, match="405"):
        validate_response("get", "/groups/{g}/portfolio", 405, {"code": "NOT_FOUND", "message": "x"})


def test_helper_fails_on_unknown_path():
    with pytest.raises(AssertionError, match="/nope"):
        validate_response("get", "/nope", 200, {})

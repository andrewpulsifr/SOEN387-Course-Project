"""Offline final-contract examples; live conformance still uses the served contract.

CR-01/CR-03: contract first (Chapter 2 §2.8). The staged candidate is an
engineering extension; these checks do not claim its handlers exist yet.
"""

from copy import deepcopy
import json

import pytest
import yaml
from jsonschema import Draft202012Validator, ValidationError

from contract import CONTRACT_PATH, load_contract

CANDIDATE_PATH = CONTRACT_PATH.with_name("clearfolio-final-candidate.yaml")
COLLECTION = "/groups/{g}/proposals"
DETAIL = COLLECTION + "/{p}"
ANALYSIS = DETAIL + "/scenarios"
REVIEW = DETAIL + "/reviews"
APPLY = DETAIL + "/commit"
POLL = "/groups/{g}/scenarios/{s}"


@pytest.fixture(scope="module")
def candidate():
    return yaml.safe_load(CANDIDATE_PATH.read_text())


def resolved(spec, value):
    if "$ref" in value:
        for key in value["$ref"].removeprefix("#/").split("/"):
            spec = spec[key]
        return spec
    return value


def validate(spec, schema, value):
    Draft202012Validator({**schema, "components": spec["components"]}).validate(value)


def response(spec, path, status="200", method="get"):
    return resolved(spec, spec["paths"][path][method]["responses"][status])


def example(spec, path, name, status="200", method="get"):
    return response(spec, path, status, method)["content"]["application/json"]["examples"][name]["value"]


def test_candidate_is_valid_openapi_and_is_separate_from_served_contract(candidate):
    from openapi_spec_validator import validate as validate_openapi

    validate_openapi(candidate)
    validate_openapi(load_contract())
    assert CANDIDATE_PATH != CONTRACT_PATH
    assert REVIEW not in load_contract()["paths"]
    assert "get" not in load_contract()["paths"][COLLECTION]
    assert candidate["info"]["version"] == "2.0.0-candidate"


def test_every_operation_and_request_has_machine_validated_examples(candidate):
    for path, item in candidate["paths"].items():
        for method, operation in item.items():
            if method not in {"get", "post"}:
                continue
            if "requestBody" in operation:
                media = operation["requestBody"]["content"]["application/json"]
                assert media["examples"], (path, "request")
                for entry in media["examples"].values():
                    validate(candidate, media["schema"], entry["value"])
            for status in operation["responses"]:
                result = response(candidate, path, status, method)
                assert set(result["content"]) == {"application/json"}
                media = result["content"]["application/json"]
                assert media["examples"], (path, status)
                for entry in media["examples"].values():
                    validate(candidate, media["schema"], entry["value"])
                for header in result.get("headers", {}).values():
                    validate(candidate, header["schema"], header["example"])


@pytest.mark.parametrize("path,method,statuses", [
    (COLLECTION, "get", {"200", "400", "401", "404", "500", "503"}),
    (REVIEW, "post", {"200", "400", "401", "403", "404", "409", "500", "503"}),
    (ANALYSIS, "post", {"202", "400", "401", "404", "409", "500", "503"}),
    (APPLY, "post", {"201", "400", "401", "403", "404", "409", "422", "500", "503"}),
])
def test_final_operation_statuses_are_pinned(candidate, path, method, statuses):
    assert set(candidate["paths"][path][method]["responses"]) == statuses


@pytest.mark.parametrize("path,required", [(COLLECTION, False), (ANALYSIS, False),
                                         (REVIEW, False), (APPLY, True)])
def test_key_requirement_and_saved_replay_examples(candidate, path, required):
    operation = candidate["paths"][path]["post"]
    headers = [resolved(candidate, p) for p in operation["parameters"]]
    [key] = [p for p in headers if p["name"] == "Idempotency-Key"]
    assert key["in"] == "header" and key["required"] is required
    assert key["schema"]["pattern"] == "^[A-Za-z0-9_-]{1,128}$"
    replay = operation["x-keyed-replay"]
    assert replay["method"] == "POST"
    assert replay["path"] == path.replace("{g}", "1").replace("{p}", "2")
    request_schema = operation["requestBody"]["content"]["application/json"]["schema"]
    validate(candidate, request_schema, json.loads(replay["bodyBytesUtf8"]))
    assert replay["first"] == replay["retry"]
    saved = replay["first"]
    media = response(candidate, path, str(saved["status"]), "post")["content"]["application/json"]
    validate(candidate, media["schema"], saved["body"])
    if path == ANALYSIS:
        assert saved["status"] == 202
        assert saved["headers"]["Location"] == saved["body"]["statusUrl"]
        location = response(candidate, path, "202", "post")["headers"]["Location"]
        validate(candidate, location["schema"], saved["headers"]["Location"])


@pytest.mark.parametrize("status", ["QUEUED", "RUNNING", "READY", "FAILED"])
def test_four_poll_examples_preserve_request_time_metadata(candidate, status):
    value = example(candidate, POLL, status.lower())
    assert value["status"] == status
    for field in ["portfolioVersion", "valuationDate", "dateRange", "fixtureVersion",
                  "calculationVersion", "observationCount", "units"]:
        assert value[field] == example(candidate, POLL, "ready")[field]
        with pytest.raises(ValidationError):
            validate(candidate, {"$ref": "#/components/schemas/Scenario"},
                     {k: v for k, v in value.items() if k != field})
    if status != "READY":
        assert value["current"] is None and value["proposed"] is None
        assert "history" not in value
        for field in ["current", "proposed", "history"]:
            invalid = {**value, field: example(candidate, POLL, "ready")[field]}
            with pytest.raises(ValidationError):
                validate(candidate, {"$ref": "#/components/schemas/Scenario"}, invalid)


@pytest.mark.parametrize("body,valid", [
    ({"verdict": "APPROVE"}, True),
    ({"verdict": "REQUEST_CHANGES", "reason": "Clarify risk."}, True),
    ({"verdict": "REQUEST_CHANGES", "reason": "x" * 500}, True),
    ({"verdict": "REQUEST_CHANGES"}, False),
    ({"verdict": "REQUEST_CHANGES", "reason": " \t\n"}, False),
    ({"verdict": "REQUEST_CHANGES", "reason": "x" * 501}, False),
    ({"verdict": "approve"}, False),
    ({"verdict": "APPROVE", "extra": True}, False),
])
def test_review_verdict_and_reason_bounds(candidate, body, valid):
    schema = {"$ref": "#/components/schemas/ReviewRequest"}
    if valid:
        validate(candidate, schema, body)
    else:
        with pytest.raises(ValidationError):
            validate(candidate, schema, body)


def test_additions_are_optional_and_failure_strings_are_open(candidate):
    failed = deepcopy(example(candidate, POLL, "failed"))
    failed["failure"]["code"] = "FUTURE_FAILURE"
    failed["failure"]["recommendedAction"] = "FUTURE_ACTION"
    validate(candidate, {"$ref": "#/components/schemas/Scenario"}, failed)
    del failed["failure"]
    validate(candidate, {"$ref": "#/components/schemas/Scenario"}, failed)
    ready = deepcopy(example(candidate, POLL, "ready"))
    for side in ["current", "proposed"]:
        assert "metricUnits" in ready[side]
        del ready[side]["metricUnits"]
    validate(candidate, {"$ref": "#/components/schemas/Scenario"}, ready)
    ready["failure"] = example(candidate, POLL, "failed")["failure"]
    with pytest.raises(ValidationError):
        validate(candidate, {"$ref": "#/components/schemas/Scenario"}, ready)


def test_proposal_collection_and_legacy_examples(candidate):
    collection = example(candidate, COLLECTION, "myProposals")
    assert collection["proposals"][0]["author"] == "g1-member"
    assert collection["proposals"][0]["reviewStatus"] == "APPROVED"
    legacy = example(candidate, DETAIL, "legacy")
    assert legacy["author"] is None
    assert legacy["reviews"] == []


def test_ready_history_and_receipt_examples_agree_with_their_snapshot(candidate):
    ready = example(candidate, POLL, "ready")
    points = ready["history"]["points"]
    assert points[0]["date"] == ready["dateRange"]["start"]
    assert points[-1]["date"] == ready["dateRange"]["end"] == ready["valuationDate"]
    assert len(points) == ready["observationCount"] + 1
    for index, point in enumerate(points):
        for side in ["current", "proposed"]:
            assert (point[side]["rollingVolatility"] is None) == (index < 20)
    receipt = example(candidate, APPLY, "receipt", "201", "post")
    assert receipt["cashCad"] == ready["proposed"]["cashCad"]
    assert receipt["holdings"] == [
        {"securityId": h["securityId"], "quantity": h["quantity"]}
        for h in ready["proposed"]["holdings"]
    ]


@pytest.mark.parametrize("path,codes", [
    (COLLECTION, {"IDEMPOTENCY_KEY_REUSED"}),
    (ANALYSIS, {"PROPOSAL_AUTHOR_UNKNOWN", "PROPOSAL_ALREADY_COMMITTED",
                "INSUFFICIENT_CASH", "INSUFFICIENT_SHARES", "IDEMPOTENCY_KEY_REUSED"}),
    (REVIEW, {"PROPOSAL_AUTHOR_UNKNOWN", "PROPOSAL_ALREADY_COMMITTED",
              "SCENARIO_NOT_READY", "IDEMPOTENCY_KEY_REUSED"}),
    (APPLY, {"PROPOSAL_AUTHOR_UNKNOWN", "PROPOSAL_ALREADY_COMMITTED", "CHANGES_REQUESTED",
             "APPROVAL_REQUIRED", "STALE_PORTFOLIO", "SCENARIO_MISMATCH", "SCENARIO_NOT_READY",
             "STALE_SCENARIO", "INSUFFICIENT_CASH", "INSUFFICIENT_SHARES", "IDEMPOTENCY_KEY_REUSED"}),
])
def test_business_conflicts_and_json_error_shape(candidate, path, codes):
    media = response(candidate, path, "409", "post")["content"]["application/json"]
    assert set(media["schema"]["allOf"][1]["properties"]["code"]["enum"]) == codes
    for code in codes:
        body = {"code": code, "message": "Conflict"}
        if code == "STALE_PORTFOLIO":
            body["currentVersion"] = 1
        validate(candidate, media["schema"], body)
        with pytest.raises(ValidationError):
            validate(candidate, media["schema"], {**body, "debug": "internal details"})


def test_every_schema_is_well_formed(candidate):
    for schema in candidate["components"]["schemas"].values():
        Draft202012Validator.check_schema(schema)

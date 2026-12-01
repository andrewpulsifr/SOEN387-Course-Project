"""Request JSON Schema validation from the authoritative OpenAPI contract."""

from functools import lru_cache
from pathlib import Path
import re

from jsonschema import Draft202012Validator, ValidationError
import yaml

from clearfolio.services.errors import InvalidRequest

CONTRACT_PATH = Path(__file__).resolve().parent.parent / "contracts" / "clearfolio-openapi.yaml"


@lru_cache(maxsize=4)
def request_validator(path):
    with CONTRACT_PATH.open(encoding="utf-8") as handle:
        contract = yaml.safe_load(handle)
    schema = contract["paths"][path]["post"]["requestBody"]["content"][
        "application/json"
    ]["schema"]
    return Draft202012Validator({**schema, "components": contract["components"]})


def validate_proposal_request(body, key=None):
    try:
        request_validator("/groups/{g}/proposals").validate(body)
    except ValidationError:
        raise InvalidRequest() from None
    validate_idempotency_key(key, required=False)


def validate_scenario_request(body):
    try:
        request_validator("/groups/{g}/proposals/{p}/scenarios").validate(body)
    except ValidationError:
        raise InvalidRequest() from None


def validate_commit_request(body, key):
    try:
        request_validator("/groups/{g}/proposals/{p}/commit").validate(body)
    except ValidationError:
        raise InvalidRequest() from None
    validate_idempotency_key(key)


def validate_idempotency_key(key, *, required=True):
    # Full-string matching also rejects the trailing newline accepted by `$`.
    if key is None and not required:
        return
    if re.fullmatch(r"[A-Za-z0-9_-]{1,128}", key or "") is None:
        raise InvalidRequest()


def validate_review_request(body, key=None):
    try:
        request_validator("/groups/{g}/proposals/{p}/reviews").validate(body)
    except ValidationError:
        raise InvalidRequest() from None
    validate_idempotency_key(key, required=False)


def validate_revision_request(body, key=None):
    try:
        request_validator("/groups/{g}/proposals/{p}/revisions").validate(body)
    except ValidationError:
        raise InvalidRequest() from None
    validate_idempotency_key(key, required=False)

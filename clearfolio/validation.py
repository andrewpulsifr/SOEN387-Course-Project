"""Request JSON Schema validation from the authoritative OpenAPI contract."""

from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError
import yaml

from clearfolio.services.errors import InvalidRequest

CONTRACT_PATH = Path(__file__).resolve().parent.parent / "contracts" / "clearfolio-openapi.yaml"


@lru_cache(maxsize=2)
def request_validator(path):
    with CONTRACT_PATH.open(encoding="utf-8") as handle:
        contract = yaml.safe_load(handle)
    schema = contract["paths"][path]["post"]["requestBody"]["content"][
        "application/json"
    ]["schema"]
    return Draft202012Validator({**schema, "components": contract["components"]})


def validate_proposal_request(body):
    try:
        request_validator("/groups/{g}/proposals").validate(body)
    except ValidationError:
        raise InvalidRequest() from None


def validate_scenario_request(body):
    try:
        request_validator("/groups/{g}/proposals/{p}/scenarios").validate(body)
    except ValidationError:
        raise InvalidRequest() from None

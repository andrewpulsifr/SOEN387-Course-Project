"""Request JSON Schema validation from the authoritative OpenAPI contract."""

from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError
import yaml

from clearfolio.services.errors import InvalidRequest

CONTRACT_PATH = Path(__file__).resolve().parent.parent / "contracts" / "clearfolio-openapi.yaml"


@lru_cache(maxsize=1)
def proposal_validator():
    with CONTRACT_PATH.open(encoding="utf-8") as handle:
        contract = yaml.safe_load(handle)
    schema = contract["paths"]["/groups/{g}/proposals"]["post"]["requestBody"]["content"][
        "application/json"
    ]["schema"]
    return Draft202012Validator({**schema, "components": contract["components"]})


def validate_proposal_request(body):
    try:
        proposal_validator().validate(body)
    except ValidationError:
        raise InvalidRequest() from None

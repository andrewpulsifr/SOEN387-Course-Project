"""Contract-test helper: validate a response body against the OpenAPI file.

Adapted from the course reference's conformance listing (Ch. 2, listing 2.3,
`schema_for`): pick the response schema for (path, method, status), carry the
components along so `$ref: '#/components/...'` resolves, and validate with
Draft202012Validator. Here it is a reusable test helper instead of a one-off
script, and it also follows `$ref` to shared responses in components/responses.

Every HTTP-seam test validates its responses through `validate_response`.
"""

from functools import lru_cache
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

CONTRACT_PATH = Path(__file__).resolve().parent.parent / "contracts" / "clearfolio-openapi.yaml"


@lru_cache(maxsize=1)
def load_contract():
    with CONTRACT_PATH.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def schema_for(method, path, status):
    """Return the JSON Schema for one response, with components attached.

    `path` is the template as written in the contract, e.g.
    "/groups/{g}/proposals/{p}". A path, method or status the contract does
    not declare is a contract violation, so it fails with AssertionError.
    """
    spec = load_contract()
    method, status = method.lower(), str(status)
    assert path in spec["paths"], f"path {path} is not in the contract"
    assert method in spec["paths"][path], f"{method.upper()} {path} is not in the contract"
    responses = spec["paths"][path][method]["responses"]
    assert status in responses, f"{method.upper()} {path} does not declare status {status}"
    response = responses[status]
    if "$ref" in response:
        response = spec["components"]["responses"][response["$ref"].split("/")[-1]]
    schema = response["content"]["application/json"]["schema"]
    return {**schema, "components": spec["components"]}


def validate_response(method, path, status, body):
    """Raise jsonschema.ValidationError if `body` breaks the contract."""
    Draft202012Validator(schema_for(method, path, status)).validate(body)

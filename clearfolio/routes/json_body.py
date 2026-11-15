"""Translate JSON decoder limits to the public malformed-request error."""

from flask import request

from clearfolio.services.errors import InvalidRequest


def request_json():
    try:
        return request.get_json()
    except RecursionError:
        # Flask handles decoder ValueError itself, but excessive nesting raises
        # RecursionError. Catch only at parsing so server bugs remain 500s.
        raise InvalidRequest() from None

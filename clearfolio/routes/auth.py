"""Authenticate bearer identities at the HTTP edge; never authorize groups."""

from functools import wraps

from flask import current_app, g, request

from clearfolio.auth import InvalidToken
from clearfolio.routes.errors import error_response


def authenticated(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        parts = request.headers.get("Authorization", "").split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return error_response("UNAUTHORIZED")
        try:
            g.subject = current_app.extensions["token_auth"].verify(parts[1])
        except InvalidToken:
            return error_response("UNAUTHORIZED")
        return view(*args, **kwargs)
    return wrapper

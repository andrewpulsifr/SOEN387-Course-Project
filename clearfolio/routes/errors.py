"""One error envelope for every failure (accepted design §2, D-0015, D-0029).

Ch. 5's `STATUS` table makes the interface own the translation from error
code to HTTP status. This module extends it the other way: every framework
HTTP error is folded onto the contract's locked catalog, so no status outside
the contract is ever returned. The body is always `{"code", "message"}` with a
generic message: never a stack trace, exception name or file path.
"""

from flask import jsonify
from werkzeug.exceptions import HTTPException

from clearfolio.services.errors import (
    Forbidden, InvalidRequest, InvalidTrade, NotFound, ServiceUnavailable, TradeConflict,
)

# code -> (status, generic message)
CATALOG = {
    "NOT_READY": (503, "The service is not ready."),
    "INVALID_REQUEST": (400, "The request is invalid."),
    "INVALID_TRADE": (422, "The trade is invalid."),
    "UNAUTHORIZED": (401, "Authentication is required."),
    "FORBIDDEN": (403, "You are not allowed to do this."),
    "NOT_FOUND": (404, "Not found."),
    "INTERNAL_ERROR": (500, "Internal server error."),
    "SERVICE_UNAVAILABLE": (503, "The service is temporarily unavailable."),
    "PROPOSAL_ALREADY_COMMITTED": (409, "The proposal is already committed."),
    "STALE_PORTFOLIO": (409, "The portfolio version has changed."),
    "SCENARIO_MISMATCH": (409, "The scenario does not belong to this proposal."),
    "SCENARIO_NOT_READY": (409, "The scenario is not ready."),
    "STALE_SCENARIO": (409, "The scenario analyzed an older portfolio version."),
    "INSUFFICIENT_CASH": (409, "The portfolio has insufficient cash."),
    "INSUFFICIENT_SHARES": (409, "The portfolio has insufficient shares."),
}

# Framework status -> catalog code. 405 is a known path with an unsupported
# method, which the contract reports as NOT_FOUND; 413 and 415 are request
# shape failures, so INVALID_REQUEST.
FRAMEWORK_STATUS = {
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "NOT_FOUND",
    503: "SERVICE_UNAVAILABLE",
}


def error_response(code, current_version=None):
    status, message = CATALOG[code]
    body = {"code": code, "message": message}
    if code == "STALE_PORTFOLIO":
        body["currentVersion"] = current_version
    return jsonify(body), status


def framework_code(status):
    """Nearest catalog code for a framework HTTP status."""
    if status in FRAMEWORK_STATUS:
        return FRAMEWORK_STATUS[status]
    return "INVALID_REQUEST" if status < 500 else "INTERNAL_ERROR"


def register(app):
    @app.errorhandler(Forbidden)
    def handle_forbidden(error):
        return error_response("FORBIDDEN")

    @app.errorhandler(TradeConflict)
    def handle_trade_conflict(error):
        return error_response(error.code, error.current_version)

    @app.errorhandler(InvalidRequest)
    def handle_invalid_request(error):
        return error_response("INVALID_REQUEST")

    @app.errorhandler(InvalidTrade)
    def handle_invalid_trade(error):
        return error_response("INVALID_TRADE")

    @app.errorhandler(NotFound)
    def handle_not_found(error):
        return error_response("NOT_FOUND")

    @app.errorhandler(ServiceUnavailable)
    def handle_unavailable(error):
        return error_response("SERVICE_UNAVAILABLE")

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return error_response(framework_code(error.code or 500))

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        # The detail goes to the server log only, never to the client.
        app.logger.error("Unhandled exception", exc_info=error)
        return error_response("INTERNAL_ERROR")

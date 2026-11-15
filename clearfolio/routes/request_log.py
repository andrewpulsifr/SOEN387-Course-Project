"""One JSON log line per request with a correlation id (accepted design §9).

Applies Ch. 10's observability concept (structured logs joined by a
correlation id) at the minimal scope the milestone asks for: no tracing or
metrics, just the per-request line. The id comes from a safe incoming `X-Request-ID` or is generated, and is
echoed in the response header. Only method, path (no query string), status,
duration and the id are logged: never headers, bodies or tokens.
"""

import json
import logging
import re
import sys
import time
import uuid

from flask import g, request

REQUEST_LOGGER = "clearfolio.request"
REQUEST_ID_HEADER = "X-Request-ID"
_SAFE_ID = re.compile(r"[A-Za-z0-9-]{1,64}")

logger = logging.getLogger(REQUEST_LOGGER)


def _configure_logger():
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


def _request_id():
    incoming = request.headers.get(REQUEST_ID_HEADER, "")
    return incoming if _SAFE_ID.fullmatch(incoming) else uuid.uuid4().hex


def register(app):
    _configure_logger()

    @app.before_request
    def start():
        g.request_id = _request_id()
        g.request_started = time.perf_counter()

    @app.after_request
    def finish(response):
        request_id = g.get("request_id") or _request_id()
        started = g.get("request_started", time.perf_counter())
        response.headers[REQUEST_ID_HEADER] = request_id
        logger.info(json.dumps({
            "requestId": request_id,
            "method": request.method,
            "path": request.path,
            "status": response.status_code,
            "durationMs": round((time.perf_counter() - started) * 1000, 3),
        }))
        return response

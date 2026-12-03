"""Shared JSON events for the API, worker and provider.

Only caller-selected operational fields enter records. Never pass raw bodies,
headers, URLs, identities or exception details to emit().
"""

from contextlib import contextmanager
from contextvars import ContextVar
import json
import logging
import os
import re
import sys
import time
import uuid

from flask import g, request

REQUEST_ID_HEADER = "X-Request-ID"
_HEALTH_PATHS = {"/health/live", "/health/ready", "/health"}
_SAFE_ID = re.compile(r"[A-Za-z0-9-]{1,64}")
_context = ContextVar("log_context", default={})


def configure_logger(name, *, level=logging.INFO):
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False
    return logger


def emit(logger, event, *, level=logging.INFO, **fields):
    logger.log(level, json.dumps({"event": event, **_context.get(), **fields}))


@contextmanager
def job_context(*, request_id, job_id, scenario_id, phase, attempt):
    token = _context.set({"requestId": request_id, "jobId": job_id,
                          "scenarioId": scenario_id, "phase": phase, "attempt": attempt})
    try:
        yield _context.get()
    finally:
        _context.reset(token)


def current_request_id():
    return _context.get().get("requestId")


def request_id():
    incoming = request.headers.get(REQUEST_ID_HEADER, "")
    return incoming if _SAFE_ID.fullmatch(incoming) else uuid.uuid4().hex


def register_request_log(app, *, logger_name="clearfolio.request"):
    logger = configure_logger(logger_name, level=os.getenv("CLEARFOLIO_LOG_LEVEL", "INFO"))

    @app.before_request
    def start():
        g.request_id = request_id()
        g.request_started = time.perf_counter()

    @app.after_request
    def finish(response):
        # Admission replay may have restored its original durable ID.
        correlation = response.headers.get(REQUEST_ID_HEADER) or g.request_id
        response.headers[REQUEST_ID_HEADER] = correlation
        # Templates avoid disclosing credentials/PII placed in a URL path.
        path = request.url_rule.rule if request.url_rule else "<unmatched>"
        status = response.status_code
        level = logging.DEBUG if path in _HEALTH_PATHS and 200 <= status < 300 else logging.INFO
        emit(logger, "http.request", level=level, requestId=correlation, method=request.method,
             path=path, status=status,
             durationMs=round((time.perf_counter() - g.request_started) * 1000, 3))
        return response

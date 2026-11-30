"""API registration for the shared, allowlisted HTTP request log."""

from service_logging import REQUEST_ID_HEADER, register_request_log as register

REQUEST_LOGGER = "clearfolio.request"

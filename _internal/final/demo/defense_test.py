"""Copy to tests/test_defense_service.py only when making the live change."""

import pytest
from jsonschema import ValidationError

from clearfolio.app import create_app
from contract import validate_response


def test_liveness_identifies_service_without_probing_dependencies(monkeypatch):
    def forbidden_probe(*args):
        pytest.fail("Liveness must not probe the database or provider")
    monkeypatch.setattr("clearfolio.routes.health.is_ready", forbidden_probe)
    client = create_app({"DATABASE_URL": "postgresql://unused"}).test_client()
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json == {"status": "live", "service": "clearfolio"}
    validate_response("get", "/health/live", 200, response.json)
    # Optional in the new contract: older status-only responses still conform.
    validate_response("get", "/health/live", 200, {"status": "live"})
    with pytest.raises(ValidationError):
        validate_response("get", "/health/live", 200,
                          {"status": "live", "service": "unexpected"})

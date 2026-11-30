"""Worker timeout envelope and adapter classification at their stable seams."""

import pytest

from clearfolio.analysis import AnalysisInvalid
from clearfolio.integrations.prices import PriceProvider
from clearfolio.worker import build_worker


def test_worker_defaults_and_configurable_timeout_envelope(monkeypatch):
    monkeypatch.setenv("CLEARFOLIO_PROVIDER_URL", "http://provider:8001")
    monkeypatch.setenv("PRICE_PROVIDER_API_KEY", "test-plan")
    worker = build_worker()
    assert worker.provider.timeout == 2 and worker.repository.idle_timeout == 10
    assert [worker.policy.ceiling(i) for i in range(1, 6)] == [0.5, 1, 2, 4, 4]
    monkeypatch.setenv("CLEARFOLIO_PROVIDER_TIMEOUT", "3")
    with pytest.raises(ValueError, match="margin"):
        build_worker()
    monkeypatch.setenv("CLEARFOLIO_WORKER_IDLE_TIMEOUT", "15")
    assert build_worker().provider.timeout == 3


@pytest.mark.parametrize("value", ["0", "-1", "nan", "inf"])
def test_worker_rejects_unbounded_configuration(monkeypatch, value):
    monkeypatch.setenv("CLEARFOLIO_PROVIDER_TIMEOUT", value)
    with pytest.raises(ValueError):
        build_worker()


@pytest.mark.parametrize("body", [None, [], {}, {"snapshotKey": "scenario-1", "status": []},
                                  {"snapshotKey": "scenario-1", "status": {}}])
def test_malformed_terminal_wire_state_is_validation_failure(monkeypatch, body):
    provider = PriceProvider("http://unused", "test-plan")
    monkeypatch.setattr(provider, "_post", lambda *args: body)
    with pytest.raises(AnalysisInvalid):
        provider.void(1)

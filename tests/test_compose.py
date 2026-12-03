"""Static checks on the Compose stack and committed environment (ticket #3).

Course: Assignment 2's compose.yaml (postgres:17, pg_isready healthcheck,
named volume, port on 127.0.0.1 only), extended with an API service that
waits for database health and reads its secrets from the environment.
The live `docker compose up` check is run by hand and by `scripts/check_dod.sh`.
"""

import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parent.parent
SECRET_KEYS = [
    "CLEARFOLIO_TOKEN_SECRET",
    "CLEARFOLIO_TOKEN_ISSUER",
    "CLEARFOLIO_TOKEN_AUDIENCE",
    "CLEARFOLIO_DATABASE_URL",
]


@pytest.fixture(scope="module")
def compose():
    return yaml.safe_load((REPO / "compose.yaml").read_text(encoding="utf-8"))


def env_example():
    pairs = {}
    for line in (REPO / ".env.example").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            key, _, value = line.partition("=")
            pairs[key.strip()] = value.strip()
    return pairs


@pytest.mark.dod10
def test_database_is_postgres_17_with_healthcheck_volume_and_local_port(compose):
    db = compose["services"]["db"]
    assert db["image"] == "postgres:17"
    assert "pg_isready" in " ".join(db["healthcheck"]["test"])
    [volume] = db["volumes"]
    name = volume.split(":")[0]
    assert name in compose["volumes"]
    assert all(str(port).startswith("127.0.0.1:") for port in db["ports"])


@pytest.mark.dod10
def test_api_waits_for_database_health_and_binds_localhost(compose):
    api = compose["services"]["api"]
    assert api["build"]
    assert api["depends_on"]["db"]["condition"] == "service_healthy"
    [port] = api["ports"]
    assert port.startswith("127.0.0.1:")
    assert "${API_PORT" in port
    assert ":5000" not in port


def test_api_reads_secrets_from_the_environment_not_literals(compose):
    env = compose["services"]["api"]["environment"]
    for key in SECRET_KEYS:
        assert re.fullmatch(r"\$\{" + key + r":\?[^}]*\}", env[key]), key


@pytest.mark.dod8
def test_compose_explicitly_disables_debug(compose):
    assert compose["services"]["api"]["environment"]["CLEARFOLIO_DEBUG"] == "0"


def test_price_fixture_is_explicit_configuration_defaulting_to_v1(compose):
    env = compose["services"]["api"]["environment"]
    assert env["CLEARFOLIO_PRICE_FIXTURE"] == "${CLEARFOLIO_PRICE_FIXTURE:-prices-v1}"
    assert env_example()["CLEARFOLIO_PRICE_FIXTURE"] == "prices-v1"


@pytest.mark.parametrize("filename", ["compose.yaml", "compose.demo.yaml"])
def test_both_http_services_allow_debug_logging_with_info_default(filename):
    services = yaml.safe_load((REPO / filename).read_text(encoding="utf-8"))["services"]
    for name in ("api", "price-provider"):
        assert services[name]["environment"]["CLEARFOLIO_LOG_LEVEL"] == "${CLEARFOLIO_LOG_LEVEL:-INFO}"
    assert env_example()["CLEARFOLIO_LOG_LEVEL"] == "INFO"


def test_env_example_holds_every_key_with_dev_only_values():
    pairs = env_example()
    assert pairs["API_PORT"] == "8000"
    for key in SECRET_KEYS:
        assert pairs[key], key
    assert "dev-only" in pairs["CLEARFOLIO_TOKEN_SECRET"]


def test_dev_token_secret_appears_in_no_source_file():
    secret = env_example()["CLEARFOLIO_TOKEN_SECRET"]
    sources = [*REPO.glob("clearfolio/**/*.py"), *REPO.glob("tests/**/*.py"),
               REPO / "compose.yaml", REPO / "Dockerfile", REPO / "README.md"]
    for path in sources:
        assert secret not in path.read_text(encoding="utf-8"), path


def test_provider_is_independent_internal_and_credentialed(compose):
    provider = compose["services"]["price-provider"]
    assert provider["build"]["dockerfile"] == "Dockerfile.provider"
    assert provider["expose"] == ["8001"]
    assert "ports" not in provider
    assert "depends_on" not in provider
    assert "/health" in " ".join(provider["healthcheck"]["test"])
    for name in ("PRICE_PROVIDER_API_KEY", "PRICE_PROVIDER_INSPECTION_KEY"):
        assert provider["environment"][name] == "${" + name + ":-}"
        assert env_example()[name]
    dockerfile = (REPO / "Dockerfile.provider").read_text()
    assert '"--workers", "1", "--threads", "8"' in dockerfile
    assert "COPY price_provider ./price_provider" in dockerfile
    assert provider["environment"]["PRICE_PROVIDER_CONTROL_ENABLED"] == "${PRICE_PROVIDER_CONTROL_ENABLED:-0}"
    assert provider["environment"]["PRICE_PROVIDER_CONTROL_KEY"] == "${PRICE_PROVIDER_CONTROL_KEY:-}"
    assert env_example()["PRICE_PROVIDER_CONTROL_ENABLED"] == "0"


def test_four_service_startup_and_runtime_health(compose):
    services = compose["services"]
    assert set(services) == {"db", "api", "price-provider", "worker"}
    assert "/health/ready" in " ".join(services["api"]["healthcheck"]["test"])
    worker = services["worker"]
    assert worker["depends_on"]["db"]["condition"] == "service_healthy"
    assert worker["depends_on"]["price-provider"]["condition"] == "service_healthy"
    assert "clearfolio.worker_health" in " ".join(worker["healthcheck"]["test"])
    assert worker["healthcheck"]["interval"] == "2s"
    assert worker["healthcheck"]["retries"] == 1
    assert worker["environment"]["CLEARFOLIO_PROVIDER_URL"] == "${CLEARFOLIO_PROVIDER_URL:-http://price-provider:8001}"
    assert "CLEARFOLIO_WORKER_HEARTBEAT" in worker["environment"]

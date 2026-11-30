"""One attempt owns one PostgreSQL lock; backoff never holds it."""

from datetime import datetime, timedelta, timezone

import psycopg

from clearfolio.db.analysis import AnalysisRepository
from clearfolio.integrations.prices import PriceProvider
from clearfolio.services.analysis import AnalysisWorker, RetryPolicy
from test_async_admission import admit
from test_price_provider import CONFIG, http, live_provider
from test_proposals import client, draft, headers  # noqa: F401
from test_portfolio import portfolio_db  # noqa: F401


CONTROL = {**CONFIG, "CONTROL_ENABLED": True, "CONTROL_KEY": "test-control"}


def job_row(url):
    with psycopg.connect(url) as conn:
        return conn.execute("SELECT attempts, void_attempts, phase, status, next_attempt_at, "
                            "original_reason, dead_letter FROM outbox ORDER BY id LIMIT 1").fetchone()


def due(url):
    with psycopg.connect(url) as conn:
        conn.execute("UPDATE outbox SET next_attempt_at = now() - interval '1 second'")


def worker(url, provider, **kwargs):
    return AnalysisWorker(AnalysisRepository(url), PriceProvider(provider, "test-plan", timeout=0.1),
                          policy=RetryPolicy(), jitter=lambda cap: cap, **kwargs)


def test_claim_skip_locked_and_rollback_does_not_consume_budget(client, portfolio_db):
    admit(client, draft(client).json["proposalId"])
    repo = AnalysisRepository(portfolio_db)
    try:
        with repo.claim() as attempt:
            assert attempt is not None
            with repo.claim() as other:
                assert other is None
            attempt.count_processing()
            raise RuntimeError("crash")
    except RuntimeError:
        pass
    assert job_row(portfolio_db)[0] == 0
    with repo.claim() as attempt:
        assert attempt is not None


def test_real_503_commits_budget_next_time_and_visible_running(client, portfolio_db):
    accepted = admit(client, draft(client).json["proposalId"]).json
    with live_provider(CONTROL) as provider:
        http(provider, "/_control", {"mode": "503", "times": 3}, {"X-Control-Key": "test-control"})
        runner = worker(portfolio_db, provider)
        before = datetime.now(timezone.utc)
        assert runner.run_once()
        row = job_row(portfolio_db)
        assert row[0] == 1 and row[4] >= before + timedelta(seconds=0.5)
        assert not runner.run_once()
        assert client.get(accepted["statusUrl"], headers=headers()).json["status"] == "RUNNING"
        due(portfolio_db)
        before = datetime.now(timezone.utc)
        runner.run_once()
        row = job_row(portfolio_db)
        assert row[0] == 2 and row[4] >= before + timedelta(seconds=1)


def test_terminal_reclaim_closes_without_provider_calls(client, portfolio_db):
    admit(client, draft(client).json["proposalId"])
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE scenarios SET status = 'FAILED'")
    runner = worker(portfolio_db, "http://unreachable")
    assert runner.run_once()
    assert job_row(portfolio_db)[:4] == (0, 0, "processing", "done")

"""Both consumer generations at the HTTP and real Chromium boundaries (#36)."""

import psycopg
from psycopg.types.json import Jsonb
import pytest
from jsonschema import ValidationError
from playwright.sync_api import expect

from consumer_readers import milestone_read
from contract import validate_response
from live_server import live_server
from test_async_admission import admit
from test_browser_analysis import is_analyze, is_scenario_read, open_page, wait
from test_browser_proposals import create, is_read
from test_portfolio import portfolio_db  # noqa: F401
from test_proposals import client, draft, headers  # noqa: F401
from test_scenarios import ready

POLL = "/groups/{g}/scenarios/{s}"


def test_failure_is_optional_and_only_valid_on_failed(client, portfolio_db):
    accepted = admit(client, draft(client).json["proposalId"]).json
    body = client.get(accepted["statusUrl"], headers=headers()).json
    detail = {"code": "PROVIDER_UNAVAILABLE", "message": "Analysis could not complete.",
              "recommendedAction": "REQUEST_NEW_SCENARIO"}
    for status in ("QUEUED", "RUNNING", "FAILED"):
        body["status"] = status
        validate_response("get", POLL, 200, body)
        extended = {**body, "failure": detail}
        if status == "FAILED":
            validate_response("get", POLL, 200, extended)
            assert milestone_read(extended) == milestone_read(body)
        else:
            with pytest.raises(ValidationError):
                validate_response("get", POLL, 200, extended)
    # Even a stale stored detail must not escape with a non-FAILED status.
    with psycopg.connect(portfolio_db) as conn:
        conn.execute("UPDATE scenarios SET failure = %s", (Jsonb(detail),))
    assert "failure" not in client.get(accepted["statusUrl"], headers=headers()).json
    _, body = ready(client, draft(client).json["proposalId"])
    with pytest.raises(ValidationError):
        validate_response("get", POLL, 200, {**body, "failure": detail})


FAILURES = [
    (None, "Analysis failed. No saved comparison is available.", False),
    (("FUTURE_CODE", "REQUEST_NEW_SCENARIO"), "Supplied explanation <b>as text</b>.", False),
    (("PROVIDER_UNAVAILABLE", "FUTURE_ACTION"), "Supplied explanation <b>as text</b>.", False),
    (("PRICE_DATA_INVALID", "NONE"), "Supplied explanation <b>as text</b>.", False),
    (("PROPOSAL_ALREADY_COMMITTED", "NONE"), "Supplied explanation <b>as text</b>.", False),
    (("ANALYSIS_REQUIRES_SUPPORT", "NONE"), "Analysis needs support review.", False),
    (("PRICES_TEMPORARILY_UNAVAILABLE", "REQUEST_LATER"), "Prices are temporarily unavailable.", False),
    (("PROVIDER_UNAVAILABLE", "REQUEST_NEW_SCENARIO"), "Analysis could not complete.", True),
]


@pytest.mark.browser
@pytest.mark.parametrize("vocabulary,message,retry", FAILURES)
def test_workspace_terminal_failure_vocabulary(page, portfolio_db, vocabulary, message, retry):
    with live_server(portfolio_db, config={"DEMO_MODE": True}, analysis=False) as origin:
        open_page(page, origin)
        create(page, portfolio_db)
        with page.expect_response(is_analyze) as response:
            page.click("#analyze")
        accepted = response.value.json()
        detail = None if vocabulary is None else dict(
            code=vocabulary[0], message=message, recommendedAction=vocabulary[1])
        with psycopg.connect(portfolio_db) as conn:
            conn.execute("UPDATE scenarios SET status = 'FAILED', failure = %s WHERE id = %s",
                         (Jsonb(detail) if detail else None, accepted["scenarioId"]))
        expect(page.locator("#scenario-error-heading")).to_contain_text("FAILED")
        expect(page.locator("#scenario-error-text")).to_contain_text(message)
        assert page.locator("#scenario-error-text b").count() == 0
        expect(page.locator("#scenario-view")).to_be_hidden()
        expect(page.locator("#commit")).to_be_disabled()
        button = page.locator("#analyze")
        if retry:
            expect(button).to_have_text("Request new scenario")
            expect(button).to_be_visible()
        else:
            expect(button).to_be_hidden()
        if vocabulary and vocabulary[1] == "REQUEST_LATER":
            expect(page.locator("#scenario-error-text")).to_contain_text("Try again later")
        # Drain the browser event loop beyond two polling intervals: terminal
        # status, not the optional vocabulary, must end automatic GETs.
        reads = []
        page.on("response", lambda r: is_scenario_read(r) and reads.append(r.url))
        wait(page, 650)
        assert reads == []


@pytest.mark.browser
@pytest.mark.parametrize("gate,expected", [("allowed", 202), ("cash", 409), ("membership", 404)])
def test_new_scenario_action_uses_fresh_key_and_server_checks(page, portfolio_db, gate, expected):
    with live_server(portfolio_db, config={"DEMO_MODE": True}, analysis=False) as origin:
        open_page(page, origin)
        create(page, portfolio_db)
        # Analyze refreshes the proposal after terminal polling. Finish that
        # read before changing membership, so only the explicit retry sees it.
        with page.expect_response(is_read):
            with page.expect_response(is_analyze) as first:
                page.click("#analyze")
            detail = {"code": "PROVIDER_UNAVAILABLE", "message": "Analysis could not complete.",
                      "recommendedAction": "REQUEST_NEW_SCENARIO"}
            with psycopg.connect(portfolio_db) as conn:
                conn.execute("UPDATE scenarios SET status = 'FAILED', failure = %s", (Jsonb(detail),))
            expect(page.locator("#analyze")).to_have_text("Request new scenario")
        expect(page.locator("#analyze")).to_be_enabled()
        with psycopg.connect(portfolio_db) as conn:
            if gate == "cash":
                conn.execute("UPDATE portfolios SET cash_cents = 0 WHERE group_id = 1")
            elif gate == "membership":
                conn.execute("DELETE FROM memberships WHERE user_id = "
                             "(SELECT id FROM users WHERE subject = 'g1-member')")
        with page.expect_response(is_analyze) as second:
            page.click("#analyze")
        assert second.value.status == expected
        key1 = first.value.request.headers["idempotency-key"]
        key2 = second.value.request.headers["idempotency-key"]
        assert key1 and key2 and key1 != key2
        with psycopg.connect(portfolio_db) as conn:
            assert conn.execute("SELECT count(*) FROM scenarios").fetchone()[0] == (2 if expected == 202 else 1)

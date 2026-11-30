"""Chromium observes all statuses from real PostgreSQL and provider responses."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from playwright.sync_api import expect

from live_server import live_server
from test_analysis_worker import CONTROL, worker
from test_browser_analysis import is_analyze, is_scenario_read, open_page
from test_browser_proposals import create
from test_compensation import arm
from test_portfolio import portfolio_db  # noqa: F401
from test_price_provider import live_provider


@pytest.mark.browser
def test_workspace_polls_queued_running_ready_and_failed(page, portfolio_db):
    config = {"DEMO_MODE": True, "DEMO_LAUNCH_ID": "async-browser"}
    with live_server(portfolio_db, config=config, analysis=False) as origin:
        with live_provider(CONTROL) as provider:
            seen = []
            page.on("response", lambda r: is_scenario_read(r) and seen.append(r.json()["status"]))
            open_page(page, origin)
            create(page, portfolio_db)
            with page.expect_response(is_analyze):
                page.click("#analyze")
            expect(page.locator("#scenario-error-heading")).to_contain_text("QUEUED")
            expect(page.locator("#scenario-view")).to_be_hidden()
            runner = worker(portfolio_db, provider)
            runner.provider.timeout = 2
            arm(provider, "delay", delay=1)
            with ThreadPoolExecutor(max_workers=1) as pool:
                pending = pool.submit(runner.run_once)
                expect(page.locator("#scenario-error-heading")).to_contain_text("RUNNING")
                assert pending.result()
            expect(page.locator("#scenario-state")).to_have_text("READY")
            expect(page.locator("#proposal-analysis")).to_contain_text("READY")
            arm(provider, "malformed")
            with page.expect_response(is_analyze):
                page.click("#analyze")
            expect(page.locator("#scenario-error-heading")).to_contain_text("QUEUED")
            runner.run_once()  # commit compensation, no void yet
            runner.run_once()  # reconcile and publish FAILED
            expect(page.locator("#scenario-error-heading")).to_contain_text("FAILED")
            expect(page.locator("#scenario-error-text")).to_have_text("Prices could not be validated.")
            expect(page.locator("#scenario-view")).to_be_hidden()
            assert {"QUEUED", "RUNNING", "READY", "FAILED"} <= set(seen)

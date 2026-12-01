"""Chromium operates the published revision forms before workspace adoption."""

import json

import pytest
from playwright.sync_api import expect

from clearfolio.auth import TokenAuth
from test_browser_scenario import operation, open_try_it_out, shown_response
from test_browser_swagger import CAPTURE_OPTIONS, assert_token_not_stored, click_and_capture
from test_portfolio import portfolio_db  # noqa: F401
from test_revisions import CHANGED, ORIGINAL, create, history, origin  # noqa: F401


@pytest.mark.browser
def test_swagger_edits_same_id_reads_history_and_shows_stale_conflict(page, origin, pytestconfig):
    for option in CAPTURE_OPTIONS:
        assert pytestconfig.getoption(option) == "off"
    p = create(origin)
    token = TokenAuth.from_environment().mint("g1-member")
    page.goto(origin + "/docs")
    page.locator(".auth-wrapper button.authorize").click()
    dialog = page.locator(".dialog-ux .modal-ux")
    dialog.get_by_role("textbox", name="auth-bearer-value").fill(token)
    bearer = dialog.locator("form").filter(has_text="bearerAuth (http, Bearer)")
    bearer.get_by_role("button", name="Apply credentials").click()
    bearer.get_by_role("button", name="Close", exact=True).click()
    expect(dialog).to_be_hidden()

    edit = operation(page, "proposals", "reviseProposal")
    open_try_it_out(edit)
    edit.locator("input[placeholder='g']").fill("1")
    edit.locator("input[placeholder='p']").fill(str(p))
    edit.locator("textarea.body-param__text").fill(json.dumps({"expectedRevision": 1, **CHANGED}))
    url = f"{origin}/groups/1/proposals/{p}/revisions"
    response = click_and_capture(page, edit.get_by_role("button", name="Execute"), url)
    assert response.status == 200
    expect(edit.locator(".live-responses-table tbody .response-col_status")).to_have_text("200")
    assert shown_response(edit) == (200, {"proposalId": p, "revision": 2, **CHANGED})

    read = operation(page, "proposals", "getProposalRevisions")
    open_try_it_out(read)
    read.locator("input[placeholder='g']").fill("1")
    read.locator("input[placeholder='p']").fill(str(p))
    response = click_and_capture(page, read.get_by_role("button", name="Execute"), url)
    assert response.status == 200
    expect(read.locator(".live-responses-table tbody .response-col_status")).to_have_text("200")
    status, rendered = shown_response(read)
    assert status == 200 and rendered == history(origin, p)
    assert rendered["revisions"][0]["securityId"] == ORIGINAL["securityId"]
    assert rendered["revisions"][1]["securityId"] == CHANGED["securityId"]

    response = click_and_capture(page, edit.get_by_role("button", name="Execute"), url)
    assert response.status == 409
    expect(edit.locator(".live-responses-table tbody .response-col_status")).to_have_text("409")
    assert shown_response(edit)[1]["code"] == "STALE_REVISION"
    assert_token_not_stored(page, token)

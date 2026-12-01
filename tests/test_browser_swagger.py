"""Real Chromium drives Swagger UI against a live service (ticket #22).

Course: Ch. 2 §2.8, listing 2.3 (`schema_for`): validate the running service's
actual responses against the contract. Ch. 5 §5.5: test at the public boundary
the client sees. Extended here from a urllib client to a browser client: real
Chromium clicks Swagger UI's controls, the request goes over HTTP to the
production app factory in a separate process (`live_server`), and the data sits
in a disposable, seeded PostgreSQL database (`fresh_db`). The rendered values
are compared with an independent SQL readback, and the read must leave
balances, holdings, version and ledger unchanged.

Rows of `docs/control-inventory.md` are executed by the tests named in
`EXECUTED_ROWS`; `tests/test_control_inventory.py` keeps the two in step.

Missing packages or browsers fail; nothing here is ever skipped.
"""

import hmac
import json
from urllib.parse import urlsplit

import psycopg
import pytest

try:
    import pytest_playwright  # noqa: F401 (the plugin supplies the page fixture)
    from playwright.sync_api import expect
except ImportError as exc:  # pragma: no cover - exercised only on a broken setup
    pytest.fail(
        f"Browser tests need the pinned Playwright stack ({exc}). Run "
        "`python3 -m pip install -r requirements-test.txt`, "
        "`python3 -m pip install pytest-playwright` and "
        "`python3 -m playwright install chromium`.",
        pytrace=False,
    )

from clearfolio.auth import TokenAuth
from clearfolio.db.seed import seed
from contract import validate_response
from live_server import live_server

OPERATION = "#operations-portfolio-getPortfolio"
LIVE_ROW = f"{OPERATION} .live-responses-table tbody tr.response"
LIVE_STATUS = f"{LIVE_ROW} .response-col_status"
CAPTURE_OPTIONS = ("tracing", "video", "screenshot")
# Chromium logs every non-2xx fetch; the 401 below is the planned error demo.
EXPECTED_CONSOLE_ERROR = "status of 401 (UNAUTHORIZED)"


def persisted_state(url):
    """Independent SQL readback of everything a portfolio read must not change."""
    with psycopg.connect(url) as conn:
        cash, version = conn.execute(
            "SELECT cash_cents, version FROM portfolios WHERE group_id = 1"
        ).fetchone()
        holdings = conn.execute(
            "SELECT security_id, quantity FROM holdings WHERE group_id = 1 ORDER BY security_id"
        ).fetchall()
        ledger = conn.execute("SELECT * FROM ledger_transactions ORDER BY 1").fetchall()
    return {"cash_cents": cash, "version": version, "holdings": holdings, "ledger": ledger}


@pytest.fixture
def seeded_origin(fresh_db):
    """Origin of the production app in a separate process on the seeded database."""
    seed(fresh_db)
    with live_server(fresh_db) as url:
        yield url


@pytest.fixture
def evidence(page, seeded_origin):
    """Record console errors, failed requests and every request's origin."""
    seen = {"console_errors": [], "failed": [], "origins": set()}
    page.on("console", lambda m: m.type == "error" and seen["console_errors"].append(m.text))
    page.on("requestfailed", lambda r: seen["failed"].append(r.url))
    page.on("request", lambda r: seen["origins"].add(
        "{0.scheme}://{0.netloc}".format(urlsplit(r.url))))
    return seen


def click_and_capture(page, button, url):
    """Click a control and return the actual HTTP response it caused for url."""
    with page.expect_response(lambda r: r.url == url) as info:
        button.click()
    return info.value


def live_response(page):
    """The status and JSON body Swagger UI renders under 'Server response'."""
    status = page.locator(LIVE_STATUS).inner_text().strip()
    body = page.locator(f"{LIVE_ROW} .response-col_description pre.microlight").first.inner_text()
    return int(status), json.loads(body)


def token_only_inside_masked_curl(page, token):
    """True when every place the token is rendered sits inside the curl block."""
    return page.evaluate(
        """token => {
            const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
            for (let n = walker.nextNode(); n; n = walker.nextNode()) {
                if (n.nodeValue.includes(token) && !n.parentElement.closest('.curl-command')) {
                    return false;
                }
            }
            return ![...document.querySelectorAll('input, textarea')]
                .some(el => el.value.includes(token));
        }""",
        token,
    )


def assert_token_not_stored(page, token):
    # The result is bound first so a failure report never prints the token.
    stored = page.evaluate(
        """token => [localStorage, sessionStorage].some(store =>
            Object.keys(store).some(k => (store.getItem(k) || '').includes(token)))""",
        token,
    )
    assert not stored, "token written to browser storage"


@pytest.mark.browser
def test_swagger_controls_read_the_seeded_portfolio_without_changing_it(
    page, seeded_origin, evidence, fresh_db, browser_name, pytestconfig, tmp_path,
):
    assert browser_name == "chromium", "ticket #22 requires Chromium"
    for option in CAPTURE_OPTIONS:
        # Traces, videos and failure screenshots would capture the bearer token.
        assert pytestconfig.getoption(option) == "off", f"--{option} must stay off"
    token = TokenAuth.from_environment().mint("g1-member")  # memory only
    read_url = seeded_origin + "/groups/1/portfolio"
    before = persisted_state(fresh_db)
    assert before == {"cash_cents": 10000, "version": 0, "holdings": [("A", 1)], "ledger": []}

    page.goto(seeded_origin + "/docs")
    operation = page.locator(OPERATION)
    try_out = operation.get_by_role("button", name="Try it out")

    # SW-01: expand the collapsed operation disclosure.
    expect(operation.locator(".opblock-summary")).to_be_visible()
    expect(try_out).to_have_count(0)
    operation.locator(".opblock-summary").click()
    expect(try_out).to_be_enabled()
    for code in ("200", "401", "404", "500", "503"):
        expect(operation.locator(f"tr.response[data-code='{code}']")).to_be_visible()

    # SW-02: Try it out makes the group input editable and shows Execute.
    try_out.click()
    group_input = operation.locator("input[placeholder='g']")
    execute = operation.get_by_role("button", name="Execute")
    expect(group_input).to_be_editable()
    expect(execute).to_be_visible()

    # SW-03: Execute with the required g empty is refused in the page.
    requests = []
    page.on("request", lambda r: "/groups/" in r.url and requests.append(r.url))
    execute.click()
    expect(group_input).to_have_class("invalid")
    expect(group_input).to_have_attribute("title", "Required field is not provided")
    assert requests == [], "an invalid form must not send a request"

    # SW-04 (expected error demo): no authorization -> 401 with the Error schema.
    group_input.fill("1")
    response = click_and_capture(page, execute, read_url)
    expect(group_input).not_to_have_class("invalid")  # recovered from SW-03
    assert response.status == 401
    validate_response("get", "/groups/{g}/portfolio", 401, response.json())
    assert response.json()["code"] == "UNAUTHORIZED"
    expect(page.locator(LIVE_STATUS)).to_have_text("401")
    assert live_response(page) == (401, response.json())

    # SW-05: Authorize dialog accepts the bearer token, then closes.
    page.locator(".auth-wrapper button.authorize").click()
    dialog = page.locator(".dialog-ux .modal-ux")
    expect(dialog).to_be_visible()
    dialog.get_by_role("textbox", name="auth-bearer-value").fill(token)
    bearer = dialog.locator("form").filter(has_text="bearerAuth (http, Bearer)")
    bearer.get_by_role("button", name="Apply credentials").click()
    expect(dialog.get_by_role("heading", name="Authorized")).to_be_visible()
    expect(dialog.locator("code", has_text="******")).to_be_visible()
    expect(dialog.get_by_role("button", name="Remove authorization")).to_be_visible()
    bearer.get_by_role("button", name="Close", exact=True).click()
    expect(dialog).to_be_hidden()
    assert_token_not_stored(page, token)

    # SW-06: Execute with authorization performs the real authenticated read.
    response = click_and_capture(page, execute, read_url)
    sent = hmac.compare_digest(
        response.request.header_value("authorization") or "", "Bearer " + token)
    assert sent, "bearer header not sent"
    assert response.status == 200
    body = response.json()
    validate_response("get", "/groups/{g}/portfolio", 200, body)
    expect(page.locator(LIVE_STATUS)).to_have_text("200")
    shown_status, shown = live_response(page)
    assert shown_status == 200 and shown == body
    # Visible values against the seeded database, read independently with SQL.
    assert shown == {"groupId": 1, "cashCad": "100.00",
                     "holdings": [{"securityId": "A", "quantity": 1}], "version": 0}
    assert int(shown["cashCad"].replace(".", "")) == before["cash_cents"]
    assert [(h["securityId"], h["quantity"]) for h in shown["holdings"]] == before["holdings"]
    assert shown["version"] == before["version"]

    # The read mutates nothing.
    assert persisted_state(fresh_db) == before

    # Sanitized baseline screenshot: the only rendering of the token is the curl block.
    contained = token_only_inside_masked_curl(page, token)
    assert contained, "token rendered outside the masked curl block"
    shot = tmp_path / "swagger-baseline.png"
    page.screenshot(path=shot, full_page=True, mask=[page.locator(".curl-command")])
    assert shot.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert_token_not_stored(page, token)

    # Console and network: same-origin only, nothing failed, only the planned 401.
    assert evidence["origins"] == {seeded_origin}
    assert evidence["failed"] == []
    assert all(EXPECTED_CONSOLE_ERROR in text for text in evidence["console_errors"]), \
        evidence["console_errors"]


# Sequential page state: one case executes all six rows, step by step above.
EXECUTED_ROWS = {
    row: test_swagger_controls_read_the_seeded_portfolio_without_changing_it
    for row in ("SW-01", "SW-02", "SW-03", "SW-04", "SW-05", "SW-06")
}



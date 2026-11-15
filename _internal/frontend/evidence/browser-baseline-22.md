# Ticket #22 browser baseline evidence

Run 2026-11-15, headless, from the ticket-run environment (macOS 27.2.1 arm64,
CPython 3.13.5). No credentials appear in this file or the screenshot.

## Versions

| Component | Version |
| --- | --- |
| pytest | 9.1.1 |
| pytest-playwright | 0.10.0 |
| playwright (Python) | 1.65.2 (browser build chromium v1255) |
| greenlet | 3.5.6 |
| Chromium | Chrome for Testing / headless shell 159.0.8154.6 |
| Swagger UI (vendored) | 5.29.0 (built 2025-09-29, from drf-spectacular-sidecar 2025.10.1) |

## Commands

```sh
python3 -m pip install pytest-playwright          # then pinned in requirements-test.txt
python3 -m playwright install chromium
python3 -m pytest -m browser --browser chromium   # 1 passed, 541 deselected
python3 -m pytest                                 # 542 passed (after review fixes)
```

Origin: `http://127.0.0.1:<ephemeral port>` (tests/live_server.py, production
app factory, debug off) on a disposable `clearfolio_test_*` database seeded
with the demo data and dropped afterwards.

## Inventory results (docs/control-inventory.md)

| Row | Result |
| --- | --- |
| SW-01 expand operation | PASS |
| SW-02 Try it out | PASS: `g` editable, Execute visible |
| SW-03 Execute with `g` empty | PASS: `g` invalid, zero requests sent |
| SW-04 Execute unauthenticated | PASS (expected error demo): 401 `UNAUTHORIZED`, Error schema valid, rendered status/body equal the captured response; invalid mark cleared |
| SW-05 Authorize dialog | PASS: "Authorized", Logout shown, dialog closed; token absent from localStorage/sessionStorage |
| SW-06 Execute authenticated | PASS: bearer header sent, 200, Portfolio schema valid; rendered body `{"groupId":1,"cashCad":"100.00","holdings":[{"securityId":"A","quantity":1}],"version":0}` equals the SQL readback (10000 cents, A×1, version 0); cash, holdings, version and ledger (0 rows) unchanged after the read |

## Console and network

- Requests: all to the page's own origin; zero failed requests.
- Console errors: one, expected: Chromium's resource log for the SW-04 401.
  No unexpected console errors.

## Defects the browser exposed (fixed in this ticket)

1. Swagger UI 4.15.5 cannot render the OpenAPI 3.1.0 contract: `/docs` showed
   "Unable to render this definition" with no operations. The earlier asset
   tests checked only that files were served. Fixed by vendoring 5.29.0.
2. The contract's `servers: http://localhost:8000` sent Execute to a fixed
   host (cross-origin from `127.0.0.1`, wrong for another `API_PORT`). Now `/`.
3. `persistAuthorization: true` copied the bearer token into localStorage.
   Now false; a reload asks for the token again.

## Screenshot

`swagger-baseline-22.png` (full page, 1280 px wide), inspected: the curl block,
the only element that renders the token (asserted before capture), is masked;
Request URL shows the live origin; the 200 response body shows CAD100.00, A×1
and version 0; the server selector shows `/`.

Missing-browser check: with `PLAYWRIGHT_BROWSERS_PATH` pointing at an empty
directory the focused run exits 1 with "Executable doesn't exist" (an error, not
a skip). Automated in `tests/test_browser_setup.py`.

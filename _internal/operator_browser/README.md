# Local payment browser

The operator page lists the latest 25 metered analyses in the local demo.
Select a row to inspect what the price provider currently knows about that
scenario, or use **Refresh provider** to check again. The analysis status in
the list comes from PostgreSQL. The detail shows the current provider evidence
and the latest saved operator finding, when one exists.

## Launch

From the repository root, start or resume the ordinary demo with its configured
demo account passcodes. Run the preparation command only if the demo images
have not been prepared.

```sh
python3 scripts/demo.py --prepare
python3 scripts/demo.py --no-open
docker compose --env-file /dev/null -f _internal/operator_browser/compose.yaml up -d --pull never
```

Open [the local payment browser](http://127.0.0.1:8388/). The helper uses the
demo network and serves the page only on the loopback address. For a custom
demo project, set `CLEARFOLIO_DEMO_PROJECT` to the launcher’s `--project` value
in the environment when starting and stopping the helper. Use
`CLEARFOLIO_OPERATOR_PORT` if 8388 is occupied. If the demo’s inspection key
has been overridden, supply the same value through
`CLEARFOLIO_OPERATOR_INSPECTION_KEY` in the Compose environment.

Run this command to stop the helper while leaving the demo running.

```sh
docker compose --env-file /dev/null -f _internal/operator_browser/compose.yaml down
```

## Smoke test

1. In the demo workspace, create and analyze a proposal. Wait for **Ready**.
2. Reload the operator page and select that scenario. It should show
   **Captured** and **1 plan unit charged**.
3. Press **Refresh provider** twice. The check time advances and the charge
   stays at one unit.
4. In a disposable demo project, stop the provider and confirm the list still
   loads while the detail shows **Provider unavailable**. Start it again and
   refresh the detail. A missing hold appears as **Charge unknown**, and
   any saved operator finding stays visible.

The automated HTTP and Chromium checks use disposable PostgreSQL databases and
the mock-provider test harness.

```sh
python3 -m pytest -q tests/test_operator_browser.py
```

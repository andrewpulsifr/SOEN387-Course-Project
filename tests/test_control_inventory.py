"""The control inventory and the browser tests stay in step (ticket #22).

Course: Ch. 2 §2.8 (conformance checks against what is published) applied to
the inventory: every row must be executed by a `browser`-marked test, and every
id a browser test claims must be a row. Browser modules publish `EXECUTED_ROWS`
(row id -> test function).
"""

import re
from pathlib import Path

import test_browser_analysis
import test_browser_commit
import test_browser_history
import test_browser_navigation
import test_browser_portfolio_history
import test_browser_proposals
import test_browser_reviews
import test_browser_scenario
import test_browser_stale
import test_browser_swagger
import test_browser_workspace
import test_browser_workspace_revisions
import test_demo_launcher

REPO = Path(__file__).resolve().parent.parent
INVENTORY = REPO / "docs" / "control-inventory.md"
BROWSER_MODULES = (test_browser_swagger, test_browser_scenario, test_browser_workspace,
                   test_browser_proposals, test_browser_analysis, test_browser_history,
                   test_browser_commit, test_browser_stale, test_demo_launcher, test_browser_reviews,
                   test_browser_navigation, test_browser_workspace_revisions,
                   test_browser_portfolio_history)
ROW = re.compile(r"^\| ([A-Z]{2,}-\d{2}) \|", re.MULTILINE)


def inventory_rows():
    return ROW.findall(INVENTORY.read_text(encoding="utf-8"))


def executed_rows():
    rows = {}
    for module in BROWSER_MODULES:
        for row, test in module.EXECUTED_ROWS.items():
            assert row not in rows, f"{row} claimed twice"
            rows[row] = test
    return rows


def test_inventory_has_the_baseline_rows():
    rows = inventory_rows()
    assert len(rows) == len(set(rows)), "duplicate inventory id"
    assert {"SW-01", "SW-06"} <= set(rows)


def test_every_inventory_row_is_executed_by_a_browser_test():
    assert set(inventory_rows()) == set(executed_rows())


def test_executing_tests_carry_the_browser_marker():
    for row, test in executed_rows().items():
        marks = {mark.name for mark in getattr(test, "pytestmark", [])}
        assert "browser" in marks, f"{row}: {test.__name__} is not marked browser"

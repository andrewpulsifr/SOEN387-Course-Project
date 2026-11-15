"""The control inventory and the browser tests stay in step (ticket #22).

Every inventory row must be executed by a `browser`-marked test, and every id a
browser test claims must be a row. Browser modules publish `EXECUTED_ROWS`
(row id -> test function). The pinned browser stack must be the installed one.
"""

import importlib.metadata
import re
from pathlib import Path

import test_browser_swagger

REPO = Path(__file__).resolve().parent.parent
INVENTORY = REPO / "docs" / "control-inventory.md"
BROWSER_MODULES = (test_browser_swagger,)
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


def test_installed_browser_stack_matches_the_pins():
    pins = dict(re.findall(r"^([\w-]+)==(\S+)$",
                           (REPO / "requirements-test.txt").read_text(encoding="utf-8"),
                           re.MULTILINE))
    assert {"pytest-playwright", "playwright", "greenlet"} <= set(pins)
    for package, version in pins.items():
        assert importlib.metadata.version(package) == version, package

"""Layering rule: a route module never imports the database layer (DoD 9).

Course basis: Ch. 5 listing 5.4, routes are translators that call the
service and nothing else. ClearFolio enforces the rule mechanically.
"""
import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ROUTES_DIR = ROOT / "clearfolio" / "routes"
ROUTES_PACKAGE = "clearfolio.routes"

# A dotted name is forbidden when one of its parts starts with a forbidden
# prefix (postgres adapter, psycopg*), or when it starts with a forbidden
# dotted path (the data layer package).
FORBIDDEN_PART_PREFIXES = ("postgres", "psycopg")
FORBIDDEN_DOTTED_PREFIXES = ("clearfolio.db", "clearfolio.data")


def _is_forbidden(dotted):
    parts = dotted.split(".")
    if any(p.startswith(FORBIDDEN_PART_PREFIXES) for p in parts):
        return True
    return any(
        dotted == pre or dotted.startswith(pre + ".")
        for pre in FORBIDDEN_DOTTED_PREFIXES
    )


def _package_of(path, package_dir, package):
    """Dotted package that holds the module at path (an __init__ is its own package)."""
    rel = path.relative_to(package_dir).with_suffix("")
    parts = list(rel.parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    else:
        parts = parts[:-1]
    return ".".join([package] + parts)


def _resolve(node, current_package):
    """Yield every dotted module name an import node can refer to."""
    if isinstance(node, ast.Import):
        for alias in node.names:
            yield alias.name
        return
    if node.level:
        base_parts = current_package.split(".")
        keep = len(base_parts) - (node.level - 1)
        base = ".".join(base_parts[: max(keep, 0)])
        if node.module:
            base = f"{base}.{node.module}" if base else node.module
    else:
        base = node.module or ""
    if base:
        yield base
    for alias in node.names:
        if alias.name != "*":
            yield f"{base}.{alias.name}" if base else alias.name


def find_violations(package_dir, package):
    """Return 'module: imports name' strings for every forbidden import."""
    found = []
    for path in sorted(Path(package_dir).rglob("*.py")):
        tree = ast.parse(path.read_text(), filename=str(path))
        current = _package_of(path, Path(package_dir), package)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                for name in _resolve(node, current):
                    if _is_forbidden(name):
                        found.append(
                            f"{path.relative_to(package_dir)}: imports {name}"
                        )
    return found


@pytest.mark.dod9
def test_routes_never_import_database_layer():
    violations = find_violations(ROUTES_DIR, ROUTES_PACKAGE)
    assert not violations, (
        "route modules must not import the database layer:\n  "
        + "\n  ".join(violations)
    )


@pytest.mark.dod9
@pytest.mark.parametrize(
    "source, expected",
    [
        ("import psycopg2\n", "imports psycopg2"),
        ("import clearfolio.postgres\n", "imports clearfolio.postgres"),
        ("from psycopg import connect\n", "imports psycopg"),
        ("import psycopg2 as pg\n", "imports psycopg2"),
        ("from clearfolio import postgres as store\n", "imports clearfolio.postgres"),
        ("from . import postgres\n", "imports clearfolio.routes.postgres"),
        ("from .postgres import conn\n", "imports clearfolio.routes.postgres"),
        ("from ..postgres import conn\n", "imports clearfolio.postgres"),
        ("from .. import data\n", "imports clearfolio.data"),
        ("from clearfolio.db import proposals\n", "imports clearfolio.db"),
        ("import clearfolio.db.portfolio as store\n", "imports clearfolio.db.portfolio"),
        ("from ..db import proposals\n", "imports clearfolio.db"),
        ("from clearfolio import db\n", "imports clearfolio.db"),
    ],
    ids=[
        "direct-driver",
        "direct-adapter",
        "from-driver",
        "aliased-driver",
        "aliased-adapter",
        "relative-sibling-name",
        "relative-sibling-module",
        "relative-parent-module",
        "relative-parent-data-layer",
        "real-db-package-from",
        "real-db-module-aliased",
        "real-db-package-relative",
        "real-db-package-name",
    ],
)
def test_planted_violation_is_detected(tmp_path, source, expected):
    pkg = tmp_path / "routes"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "bad.py").write_text(source)
    violations = find_violations(pkg, ROUTES_PACKAGE)
    assert any(v.startswith("bad.py:") and expected in v for v in violations), violations


@pytest.mark.dod9
def test_clean_module_and_service_import_pass(tmp_path):
    pkg = tmp_path / "routes"
    pkg.mkdir()
    (pkg / "ok.py").write_text(
        "import json\nfrom flask import Blueprint\nfrom .. import services\n"
        "from . import errors\n"
    )
    assert find_violations(pkg, ROUTES_PACKAGE) == []

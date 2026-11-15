"""Run from the repo root: python3 tests/run_conformance.py. Requires Compose db."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    # Use the same test-only identities and database settings as pytest and #13.
    import conftest  # noqa: F401
    import pytest
    from conformance import run_conformance

    try:
        return 0 if run_conformance() else 1
    except (Exception, pytest.fail.Exception) as error:
        print(f"Conformance harness FAILED: {error}", file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())

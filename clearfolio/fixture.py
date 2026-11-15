"""Versioned synthetic CAD prices, independent of HTTP and persistence.

The JSON stores a dated price series per security. Loaded prices are integer
cents, ready for trade execution and the historical-return calculations.
"""

from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path
import re

FIXTURE_DIR = Path(__file__).with_name("fixtures")
# Immutable packaged fixtures, chosen once at composition (never per proposal).
# Each file is named after the version it declares.
SUPPORTED_FIXTURES = {name: FIXTURE_DIR / f"{name}.json"
                      for name in ("prices-v1", "prices-demo-v2")}
DEFAULT_FIXTURE_NAME = "prices-v1"
DEFAULT_FIXTURE = SUPPORTED_FIXTURES[DEFAULT_FIXTURE_NAME]


def select_fixture(name):
    """Load a supported packaged fixture by version name; fail clearly otherwise."""
    path = SUPPORTED_FIXTURES.get(name) if isinstance(name, str) else None
    if path is None:
        raise ValueError(f"Unsupported price fixture {name!r}; supported: "
                         + ", ".join(sorted(SUPPORTED_FIXTURES)))
    fixture = load_fixture(path)
    if fixture.version != name:
        raise ValueError(f"Price fixture file for {name!r} declares {fixture.version!r}")
    return fixture


def price_to_cents(price):
    """Convert a positive decimal string exactly, rejecting fractional cents."""
    if not isinstance(price, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", price):
        raise ValueError("CAD prices must be positive decimal strings")
    whole, _, fraction = price.partition(".")
    if any(digit != "0" for digit in fraction[2:]):
        raise ValueError("CAD prices must be exact integer cents")
    cents = int(whole) * 100 + int((fraction + "00")[:2])
    if cents <= 0:
        raise ValueError("CAD prices must be positive")
    return cents


@dataclass(frozen=True)
class PriceFixture:
    version: str
    dates: tuple[date, ...]
    prices_cents: dict[str, tuple[int, ...]]

    @property
    def valuation_date(self):
        return self.dates[-1]

    def valuation_price_cents(self, security_id):
        try:
            return self.prices_cents[security_id][-1]
        except KeyError:
            raise ValueError(f"Unknown security: {security_id}") from None


def load_fixture(path=DEFAULT_FIXTURE):
    """Load 61 positive prices per security on identical, increasing ISO dates."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Fixture must be a JSON object")
    version = data.get("version")
    if not isinstance(version, str) or not version.strip() or data.get("currency") != "CAD":
        raise ValueError("Fixture requires a version and CAD currency")
    securities = data.get("securities")
    if not isinstance(securities, dict) or not securities:
        raise ValueError("Fixture requires securities")
    aligned_dates = None
    prices = {}
    for security, rows in securities.items():
        if not security or not isinstance(rows, list) or len(rows) != 61:
            raise ValueError("Each security requires 61 dated prices")
        dates = []
        cents = []
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("date"), str):
                raise ValueError("Each price requires an ISO date")
            day = date.fromisoformat(row["date"])
            if day.isoformat() != row["date"]:
                raise ValueError("Dates must use YYYY-MM-DD")
            dates.append(day)
            cents.append(price_to_cents(row.get("priceCad")))
        dates = tuple(dates)
        if any(current <= previous for previous, current in zip(dates, dates[1:])):
            raise ValueError("Fixture dates must be strictly increasing")
        if aligned_dates is not None and dates != aligned_dates:
            raise ValueError("Security dates must align")
        aligned_dates = dates
        prices[security] = tuple(cents)
    return PriceFixture(version, aligned_dates, prices)

from __future__ import annotations

import json

import pytest

from alphainsight.portfolio_loader import PortfolioValidationError, load_portfolio


def test_load_portfolio_normalizes_symbols(tmp_path):
    path = tmp_path / "portfolio.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "assets": [
                    {
                        "symbol": "nvda",
                        "shares": 1,
                        "average_cost": 100.5,
                        "tags": [" growth ", "", "ai"],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    portfolio = load_portfolio(path)

    assert portfolio.assets[0].symbol == "NVDA"
    assert portfolio.assets[0].average_cost == 100.5
    assert portfolio.assets[0].tags == ["growth", "ai"]


def test_load_portfolio_rejects_duplicate_symbols(tmp_path):
    path = tmp_path / "portfolio.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "assets": [
                    {"symbol": "NVDA", "shares": 1},
                    {"symbol": "nvda", "shares": 2},
                ],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(PortfolioValidationError):
        load_portfolio(path)


def test_load_portfolio_accepts_legacy_entry_price_alias(tmp_path):
    path = tmp_path / "portfolio.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "assets": [
                    {"symbol": "AAPL", "shares": 2, "entry_price": 150.0},
                ],
            }
        ),
        encoding="utf-8",
    )

    portfolio = load_portfolio(path)
    assert portfolio.assets[0].average_cost == 150.0


def test_load_portfolio_parses_report_profile(tmp_path):
    path = tmp_path / "portfolio.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "settings": {
                    "report_profile": {
                        "tone": "conservative",
                        "detail_level": "detailed",
                        "horizon": "long-term",
                        "focus_areas": ["risk", "valuation"],
                        "risk_preference": "low",
                    }
                },
                "assets": [{"symbol": "MSFT", "shares": 3, "average_cost": 290.0}],
            }
        ),
        encoding="utf-8",
    )

    portfolio = load_portfolio(path)
    profile = portfolio.settings.report_profile
    assert profile.tone == "conservative"
    assert profile.detail_level == "detailed"
    assert profile.horizon == "long-term"
    assert profile.focus_areas == ["risk", "valuation"]
    assert profile.risk_preference == "low"

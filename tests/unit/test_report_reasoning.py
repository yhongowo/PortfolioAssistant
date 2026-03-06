from __future__ import annotations

from datetime import date

import pandas as pd

from alphainsight.models import AlertSettings, Asset, MarketSnapshot, Portfolio, PortfolioAnalytics, PortfolioSettings
from alphainsight.report_reasoning import PortfolioReportReasoningEngine


def test_report_reasoning_returns_none_without_api_key():
    history = pd.DataFrame(
        [
            {"Open": 100, "High": 101, "Low": 99, "Close": 100, "Volume": 1000},
            {"Open": 101, "High": 102, "Low": 100, "Close": 101, "Volume": 1200},
        ],
        index=pd.date_range("2025-01-01", periods=2, freq="D"),
    )

    portfolio = Portfolio(
        schema_version="1.0",
        settings=PortfolioSettings(alerts=AlertSettings()),
        assets=[Asset(symbol="AAPL", shares=10, average_cost=90.0)],
    )
    snapshots = {
        "AAPL": MarketSnapshot(
            symbol="AAPL",
            as_of=date(2025, 1, 2),
            price=101,
            prev_close=100,
            daily_return=0.01,
            daily_high=102,
            daily_low=100,
            volume=1200,
            history=history,
        )
    }
    analytics = PortfolioAnalytics(
        total_market_value=1010,
        total_cost_basis=900,
        unrealized_pnl=110,
        unrealized_pnl_pct=110 / 900,
        known_cost_basis_weight=1.0,
        estimated_daily_return=0.01,
        estimated_daily_pnl=10,
        top_contributors=[("AAPL", 10)],
        top_detractors=[],
        sector_exposure=[("Unknown", 1.0)],
        position_rows=[],
    )

    engine = PortfolioReportReasoningEngine(api_key=None)
    assert engine.summarize(portfolio, snapshots, analytics, alerts=[]) is None

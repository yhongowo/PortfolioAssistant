from __future__ import annotations

from datetime import date

import pandas as pd

from alphainsight.models import (
    Alert,
    AlertSettings,
    Asset,
    MarketSnapshot,
    Portfolio,
    PortfolioAnalytics,
    PortfolioSettings,
    ReportNarrative,
    ReportProfile,
)
from alphainsight.reporting import render_portfolio_report


def test_render_portfolio_report_includes_llm_narrative_section():
    history = pd.DataFrame(
        [
            {"Open": 100, "High": 101, "Low": 99, "Close": 100, "Volume": 1000},
            {"Open": 101, "High": 102, "Low": 100, "Close": 101, "Volume": 1200},
        ],
        index=pd.date_range("2025-01-01", periods=2, freq="D"),
    )
    portfolio = Portfolio(
        schema_version="1.0",
        settings=PortfolioSettings(alerts=AlertSettings(), report_profile=ReportProfile()),
        assets=[Asset(symbol="AAPL", shares=10, average_cost=90)],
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
        position_rows=[
            {
                "symbol": "AAPL",
                "shares": 10.0,
                "price": 101.0,
                "average_cost": 90.0,
                "market_value": 1010.0,
                "cost_basis": 900.0,
                "unrealized_pnl": 110.0,
                "unrealized_pnl_pct": 110 / 900,
                "daily_return": 0.01,
                "daily_pnl": 10.0,
                "weight": 1.0,
            }
        ],
    )
    narrative = ReportNarrative(
        daily_brief="Portfolio is up modestly today.",
        holdings_summary="AAPL contributed all gains.",
        risk_commentary="Concentration risk remains elevated.",
        watchlist=["AAPL earnings date", "Macro rate commentary"],
    )

    report = render_portfolio_report(
        portfolio=portfolio,
        snapshots=snapshots,
        analytics=analytics,
        alerts=[Alert("AAPL", "RETURN_ZSCORE", 2.5, 2.8, "medium", {})],
        narrative=narrative,
    )

    assert "## LLM Summary & Analysis" in report
    assert "Portfolio is up modestly today." in report
    assert "AAPL earnings date" in report

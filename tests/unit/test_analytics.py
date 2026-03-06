from __future__ import annotations

from datetime import date

import pandas as pd

from alphainsight.analytics import compute_portfolio_analytics
from alphainsight.models import AlertSettings, Asset, MarketSnapshot, Portfolio, PortfolioSettings


def _snapshot(symbol: str, price: float, prev_close: float, daily_return: float) -> MarketSnapshot:
    history = pd.DataFrame(
        [
            {
                "Open": prev_close,
                "High": prev_close * 1.01,
                "Low": prev_close * 0.99,
                "Close": prev_close,
                "Volume": 1000,
            },
            {"Open": price, "High": price * 1.01, "Low": price * 0.99, "Close": price, "Volume": 1200},
        ],
        index=pd.date_range("2025-01-01", periods=2, freq="D"),
    )
    return MarketSnapshot(
        symbol=symbol,
        as_of=date(2025, 1, 2),
        price=price,
        prev_close=prev_close,
        daily_return=daily_return,
        daily_high=price * 1.01,
        daily_low=price * 0.99,
        volume=1200,
        history=history,
    )


def test_compute_portfolio_analytics_includes_cost_basis_and_unrealized_pnl():
    portfolio = Portfolio(
        schema_version="1.0",
        settings=PortfolioSettings(currency="USD", alerts=AlertSettings()),
        assets=[
            Asset(symbol="NVDA", shares=10, average_cost=90, sector="Technology"),
            Asset(symbol="TSLA", shares=5, average_cost=210, sector="Consumer Cyclical"),
        ],
    )
    snapshots = {
        "NVDA": _snapshot("NVDA", 100, 98, (100 / 98) - 1),
        "TSLA": _snapshot("TSLA", 200, 205, (200 / 205) - 1),
    }

    analytics = compute_portfolio_analytics(portfolio, snapshots)

    assert analytics.total_market_value == 2000
    assert analytics.total_cost_basis == 1950
    assert analytics.unrealized_pnl == 50
    assert round(analytics.unrealized_pnl_pct or 0, 6) == round(50 / 1950, 6)
    assert analytics.known_cost_basis_weight == 1.0
    assert len(analytics.position_rows) == 2

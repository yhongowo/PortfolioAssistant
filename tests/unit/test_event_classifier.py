from __future__ import annotations

from datetime import date

import pandas as pd

from alphainsight.event_classifier import classify_event
from alphainsight.models import MarketSnapshot


def _snapshot(daily_return: float) -> MarketSnapshot:
    history = pd.DataFrame(
        [
            {"Open": 100, "High": 101, "Low": 99, "Close": 100, "Volume": 1000},
            {
                "Open": 102,
                "High": 103,
                "Low": 100,
                "Close": 100 * (1 + daily_return),
                "Volume": 1500,
            },
        ],
        index=pd.date_range("2025-01-01", periods=2, freq="D"),
    )
    return MarketSnapshot(
        symbol="NVDA",
        as_of=date(2025, 1, 2),
        price=float(history["Close"].iloc[-1]),
        prev_close=float(history["Close"].iloc[-2]),
        daily_return=daily_return,
        daily_high=float(history["High"].iloc[-1]),
        daily_low=float(history["Low"].iloc[-1]),
        volume=float(history["Volume"].iloc[-1]),
        history=history,
    )


def test_classify_event_market_wide():
    event = classify_event(_snapshot(0.03), benchmark_returns={"SPY": 0.02})
    assert event == "MARKET_WIDE"


def test_classify_event_single_stock():
    event = classify_event(_snapshot(-0.03), benchmark_returns={"SPY": 0.001})
    assert event == "SINGLE_STOCK"

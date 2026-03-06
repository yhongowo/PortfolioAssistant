from __future__ import annotations

from datetime import date

import pandas as pd

from alphainsight.models import AlertSettings, MarketSnapshot
from alphainsight.signals import compute_atr, detect_signals


def _history_with_spike() -> pd.DataFrame:
    rows = []
    close = 100.0
    for i in range(80):
        if i == 79:
            close = close * 1.18
            volume = 3_000_000
        else:
            close = close * 1.001
            volume = 1_000_000
        rows.append(
            {
                "Open": close * 0.995,
                "High": close * 1.005,
                "Low": close * 0.99,
                "Close": close,
                "Volume": volume,
            }
        )
    df = pd.DataFrame(rows)
    df.index = pd.date_range("2025-01-01", periods=len(df), freq="D")
    return df


def test_detect_signals_triggers_multiple_indicators():
    history = _history_with_spike()
    snap = MarketSnapshot(
        symbol="NVDA",
        as_of=date(2025, 3, 21),
        price=float(history["Close"].iloc[-1]),
        prev_close=float(history["Close"].iloc[-2]),
        daily_return=float(history["Close"].pct_change().iloc[-1]),
        daily_high=float(history["High"].iloc[-1]),
        daily_low=float(history["Low"].iloc[-1]),
        volume=float(history["Volume"].iloc[-1]),
        history=history,
    )

    atr = compute_atr(history)
    metrics, alerts = detect_signals({"NVDA": snap}, AlertSettings())

    assert atr > 0
    assert metrics["NVDA"].atr_trigger
    assert metrics["NVDA"].zscore_trigger
    assert metrics["NVDA"].volume_trigger
    assert {a.signal_type for a in alerts} == {"ATR_MOVE", "RETURN_ZSCORE", "VOLUME_SPIKE"}

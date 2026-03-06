from __future__ import annotations

import math

import numpy as np
import pandas as pd

from alphainsight.models import Alert, AlertSettings, MarketSnapshot, SignalMetrics


def _true_range(history: pd.DataFrame) -> pd.Series:
    prev_close = history["Close"].shift(1)
    hl = history["High"] - history["Low"]
    hc = (history["High"] - prev_close).abs()
    lc = (history["Low"] - prev_close).abs()
    return pd.concat([hl, hc, lc], axis=1).max(axis=1)


def compute_atr(history: pd.DataFrame, window: int = 14) -> float:
    tr = _true_range(history)
    atr = tr.rolling(window=window, min_periods=window).mean().iloc[-1]
    return float(atr) if not math.isnan(float(atr)) else 0.0


def compute_return_zscore(history: pd.DataFrame, lookback: int = 60) -> float:
    returns = history["Close"].pct_change().dropna()
    if len(returns) < max(lookback // 2, 10):
        return 0.0
    window_returns = returns.iloc[-lookback:]
    std = float(window_returns.std(ddof=0))
    if std == 0:
        return 0.0
    mean = float(window_returns.mean())
    latest = float(returns.iloc[-1])
    return (latest - mean) / std


def compute_volume_ratio(history: pd.DataFrame, window: int = 20) -> float:
    if len(history) < 2:
        return 0.0
    today_volume = float(history["Volume"].iloc[-1])
    base_window = history["Volume"].iloc[-(window + 1) : -1]
    if base_window.empty:
        return 0.0
    avg = float(base_window.mean())
    if avg == 0:
        return 0.0
    return today_volume / avg


def _severity(trigger_count: int, volume_trigger: bool) -> str:
    if trigger_count >= 3:
        return "high"
    if trigger_count == 2:
        return "medium"
    if trigger_count == 1 and volume_trigger:
        return "medium"
    return "low"


def detect_signals(
    snapshots: dict[str, MarketSnapshot],
    settings: AlertSettings,
) -> tuple[dict[str, SignalMetrics], list[Alert]]:
    metrics_by_symbol: dict[str, SignalMetrics] = {}
    alerts: list[Alert] = []

    for symbol, snap in snapshots.items():
        atr_14 = compute_atr(snap.history, window=14)
        abs_move = abs(snap.price - snap.prev_close)
        atr_ratio = (abs_move / atr_14) if atr_14 > 0 else 0.0
        zscore = compute_return_zscore(snap.history, lookback=60)
        volume_ratio = compute_volume_ratio(snap.history, window=20)

        atr_trigger = abs_move > (settings.atr_k * atr_14) if atr_14 > 0 else False
        zscore_trigger = abs(zscore) > settings.zscore_threshold
        volume_trigger = volume_ratio > settings.volume_spike

        metric = SignalMetrics(
            symbol=symbol,
            atr_14=float(atr_14),
            abs_move=float(abs_move),
            atr_ratio=float(atr_ratio),
            return_zscore=float(zscore),
            volume_ratio=float(volume_ratio),
            atr_trigger=atr_trigger,
            zscore_trigger=zscore_trigger,
            volume_trigger=volume_trigger,
        )
        metrics_by_symbol[symbol] = metric

        trigger_count = int(np.sum([atr_trigger, zscore_trigger, volume_trigger]))
        if trigger_count == 0:
            continue

        severity = _severity(trigger_count, volume_trigger)
        if atr_trigger:
            alerts.append(
                Alert(
                    symbol=symbol,
                    signal_type="ATR_MOVE",
                    threshold=settings.atr_k,
                    observed_value=atr_ratio,
                    severity=severity,
                    metadata={"atr_14": atr_14, "abs_move": abs_move},
                )
            )
        if zscore_trigger:
            alerts.append(
                Alert(
                    symbol=symbol,
                    signal_type="RETURN_ZSCORE",
                    threshold=settings.zscore_threshold,
                    observed_value=zscore,
                    severity=severity,
                    metadata={"daily_return": snap.daily_return},
                )
            )
        if volume_trigger:
            alerts.append(
                Alert(
                    symbol=symbol,
                    signal_type="VOLUME_SPIKE",
                    threshold=settings.volume_spike,
                    observed_value=volume_ratio,
                    severity=severity,
                    metadata={"volume": snap.volume},
                )
            )

    return metrics_by_symbol, alerts

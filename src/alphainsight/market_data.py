from __future__ import annotations

import time
from collections.abc import Iterable
from datetime import date

import pandas as pd
import yfinance as yf

from alphainsight.models import MarketSnapshot


class MarketDataError(RuntimeError):
    pass


class MarketDataEngine:
    def __init__(
        self, history_period: str = "9mo", retries: int = 2, retry_sleep: float = 1.0
    ) -> None:
        self.history_period = history_period
        self.retries = retries
        self.retry_sleep = retry_sleep

    def fetch_symbol(self, symbol: str, as_of: date | None = None) -> MarketSnapshot:
        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                ticker = yf.Ticker(symbol)
                history = ticker.history(
                    period=self.history_period, auto_adjust=False, actions=False
                )
                if history.empty:
                    raise MarketDataError(f"No history for symbol {symbol}")

                history = history[["Open", "High", "Low", "Close", "Volume"]].dropna().copy()
                history.index = pd.to_datetime(history.index).tz_localize(None)

                if as_of is not None:
                    history = history[history.index.date <= as_of]
                if len(history) < 2:
                    raise MarketDataError(f"Insufficient history for {symbol}")

                last_row = history.iloc[-1]
                prev_row = history.iloc[-2]

                price = float(last_row["Close"])
                prev_close = float(prev_row["Close"])
                daily_return = (price / prev_close) - 1.0 if prev_close else 0.0

                return MarketSnapshot(
                    symbol=symbol,
                    as_of=history.index[-1].date(),
                    price=price,
                    prev_close=prev_close,
                    daily_return=daily_return,
                    daily_high=float(last_row["High"]),
                    daily_low=float(last_row["Low"]),
                    volume=float(last_row["Volume"]),
                    history=history,
                )
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if attempt < self.retries:
                    time.sleep(self.retry_sleep)

        raise MarketDataError(f"Failed to fetch {symbol}: {last_error}")

    def fetch_many(
        self,
        symbols: Iterable[str],
        as_of: date | None = None,
    ) -> tuple[dict[str, MarketSnapshot], dict[str, str]]:
        snapshots: dict[str, MarketSnapshot] = {}
        errors: dict[str, str] = {}
        for symbol in symbols:
            try:
                snapshots[symbol] = self.fetch_symbol(symbol, as_of=as_of)
            except MarketDataError as exc:
                errors[symbol] = str(exc)
        return snapshots, errors

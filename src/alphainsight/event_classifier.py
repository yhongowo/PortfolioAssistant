from __future__ import annotations

from typing import Literal

from alphainsight.models import MarketSnapshot

EventType = Literal["MARKET_WIDE", "SECTOR_MOVE", "SINGLE_STOCK", "UNKNOWN"]


SECTOR_ETF_MAP: dict[str, str] = {
    "Technology": "XLK",
    "Consumer Cyclical": "XLY",
    "Financial Services": "XLF",
    "Healthcare": "XLV",
    "Energy": "XLE",
    "Industrials": "XLI",
    "Communication Services": "XLC",
    "Utilities": "XLU",
    "Real Estate": "XLRE",
    "Consumer Defensive": "XLP",
    "Basic Materials": "XLB",
}


def classify_event(
    symbol_snapshot: MarketSnapshot,
    benchmark_returns: dict[str, float] | None = None,
    sector_return: float | None = None,
    peer_returns: list[float] | None = None,
) -> EventType:
    benchmark_returns = benchmark_returns or {}
    peer_returns = peer_returns or []

    symbol_ret = symbol_snapshot.daily_return
    direction = 1 if symbol_ret > 0 else -1

    market_move = benchmark_returns.get("SPY", 0.0)
    if abs(market_move) > 0.012 and market_move * direction > 0:
        return "MARKET_WIDE"

    if sector_return is not None and abs(sector_return) > 0.012 and sector_return * direction > 0:
        return "SECTOR_MOVE"

    if peer_returns:
        aligned_peers = [
            r for r in peer_returns if (r > 0 and direction > 0) or (r < 0 and direction < 0)
        ]
        if len(aligned_peers) >= 2 and abs(sum(aligned_peers) / len(aligned_peers)) > 0.015:
            return "SECTOR_MOVE"

    if abs(symbol_ret) > 0.02:
        return "SINGLE_STOCK"

    return "UNKNOWN"

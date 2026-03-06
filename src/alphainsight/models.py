from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

import pandas as pd


@dataclass(slots=True)
class AlertSettings:
    atr_k: float = 2.0
    zscore_threshold: float = 2.5
    volume_spike: float = 1.5


@dataclass(slots=True)
class PortfolioSettings:
    currency: str = "USD"
    alerts: AlertSettings = field(default_factory=AlertSettings)
    report_profile: ReportProfile = field(default_factory=lambda: ReportProfile())


@dataclass(slots=True)
class ReportProfile:
    tone: str = "balanced"
    detail_level: str = "concise"
    horizon: str = "swing"
    focus_areas: list[str] = field(default_factory=list)
    risk_preference: str = "moderate"


@dataclass(slots=True)
class Asset:
    symbol: str
    shares: float
    average_cost: float | None = None
    sector: str | None = None
    note: str | None = None
    priority: str | None = None
    tags: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Portfolio:
    schema_version: str
    settings: PortfolioSettings
    assets: list[Asset]

    @property
    def symbols(self) -> list[str]:
        return [asset.symbol for asset in self.assets]


@dataclass(slots=True)
class MarketSnapshot:
    symbol: str
    as_of: date
    price: float
    prev_close: float
    daily_return: float
    daily_high: float
    daily_low: float
    volume: float
    history: pd.DataFrame
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class SignalMetrics:
    symbol: str
    atr_14: float
    abs_move: float
    atr_ratio: float
    return_zscore: float
    volume_ratio: float
    atr_trigger: bool
    zscore_trigger: bool
    volume_trigger: bool


@dataclass(slots=True)
class Alert:
    symbol: str
    signal_type: str
    threshold: float
    observed_value: float
    severity: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class EvidenceItem:
    symbol: str
    title: str
    source: str
    publish_time: datetime | None
    summary: str
    url: str
    query: str
    score: float = 0.0


@dataclass(slots=True)
class RankedEvidence:
    symbol: str
    items: list[EvidenceItem]


@dataclass(slots=True)
class SymbolAnalysis:
    symbol: str
    observed_movement: str
    high_confidence_drivers: list[str]
    possible_drivers: list[str]
    supporting_evidence: list[str]
    risk_factors: list[str]
    upcoming_events: list[str]
    insufficient_evidence: bool = False


@dataclass(slots=True)
class PortfolioAnalytics:
    total_market_value: float
    total_cost_basis: float | None
    unrealized_pnl: float | None
    unrealized_pnl_pct: float | None
    known_cost_basis_weight: float
    estimated_daily_return: float
    estimated_daily_pnl: float
    top_contributors: list[tuple[str, float]]
    top_detractors: list[tuple[str, float]]
    sector_exposure: list[tuple[str, float]]
    position_rows: list[dict[str, float | str | None]]


@dataclass(slots=True)
class ReportNarrative:
    daily_brief: str
    holdings_summary: str
    risk_commentary: str
    watchlist: list[str]


@dataclass(slots=True)
class DebugTrace:
    sections: dict[str, Any] = field(default_factory=dict)

    def add(self, section: str, payload: Any) -> None:
        self.sections[section] = payload

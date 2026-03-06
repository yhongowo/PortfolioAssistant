from __future__ import annotations

from typing import TypedDict

from alphainsight.models import (
    Alert,
    EvidenceItem,
    MarketSnapshot,
    Portfolio,
    PortfolioAnalytics,
    ReportNarrative,
    SignalMetrics,
    SymbolAnalysis,
)


class AgentState(TypedDict, total=False):
    portfolio: Portfolio
    market_data: dict[str, MarketSnapshot]
    signals: dict[str, SignalMetrics]
    alerts: list[Alert]
    search_queries: dict[str, list[str]]
    retrieved_evidence: dict[str, list[EvidenceItem]]
    ranked_evidence: dict[str, list[EvidenceItem]]
    analysis: dict[str, SymbolAnalysis]
    report: str
    report_narrative: ReportNarrative | None
    run_meta: dict[str, str]
    portfolio_analytics: PortfolioAnalytics
    errors: dict[str, str]

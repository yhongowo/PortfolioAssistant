from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from alphainsight.analytics import compute_portfolio_analytics
from alphainsight.event_classifier import classify_event
from alphainsight.evidence_fetcher import TavilyEvidenceFetcher
from alphainsight.evidence_ranker import rank_evidence
from alphainsight.graph.state import AgentState
from alphainsight.market_data import MarketDataEngine
from alphainsight.models import Portfolio
from alphainsight.reasoning import OpenAIReasoningEngine
from alphainsight.report_reasoning import PortfolioReportReasoningEngine, ReportReasoningError
from alphainsight.reporting import render_explain_report, render_portfolio_report
from alphainsight.search_planner import plan_queries
from alphainsight.signals import detect_signals


@dataclass(slots=True)
class GraphServices:
    market_data: MarketDataEngine
    evidence_fetcher: TavilyEvidenceFetcher
    reasoning: OpenAIReasoningEngine
    report_reasoning: PortfolioReportReasoningEngine | None


def run_report_pipeline(
    portfolio: Portfolio,
    services: GraphServices,
    as_of: date | None,
) -> AgentState:
    snapshots, errors = services.market_data.fetch_many(portfolio.symbols, as_of=as_of)
    signals, alerts = detect_signals(snapshots, portfolio.settings.alerts)
    analytics = compute_portfolio_analytics(portfolio, snapshots)
    narrative = None
    if services.report_reasoning is not None:
        try:
            narrative = services.report_reasoning.summarize(portfolio, snapshots, analytics, alerts)
        except ReportReasoningError as exc:
            errors = {**errors, "__report_reasoning__": str(exc)}

    report = render_portfolio_report(
        portfolio,
        snapshots,
        analytics,
        alerts,
        market_errors=errors,
        narrative=narrative,
    )

    return {
        "portfolio": portfolio,
        "market_data": snapshots,
        "signals": signals,
        "alerts": alerts,
        "portfolio_analytics": analytics,
        "report_narrative": narrative,
        "report": report,
        "errors": errors,
    }


def run_explain_pipeline(
    portfolio: Portfolio,
    symbol: str,
    services: GraphServices,
    as_of: date | None,
    top_k: int,
) -> AgentState:
    symbol = symbol.upper()
    snapshots, errors = services.market_data.fetch_many([symbol, "SPY"], as_of=as_of)
    if symbol not in snapshots:
        raise RuntimeError(
            f"Unable to load market snapshot for {symbol}: {errors.get(symbol, 'unknown error')}"
        )

    symbol_snapshot = snapshots[symbol]
    benchmark_returns = {k: v.daily_return for k, v in snapshots.items() if k != symbol}
    event_type = classify_event(symbol_snapshot, benchmark_returns=benchmark_returns)

    queries = plan_queries(symbol, event_type)
    retrieved = services.evidence_fetcher.fetch(symbol, queries)
    ranked = rank_evidence(symbol, retrieved, top_k=top_k)
    analysis = services.reasoning.analyze(symbol, symbol_snapshot, event_type, ranked)
    report = render_explain_report(symbol, event_type, analysis, ranked)

    return {
        "portfolio": portfolio,
        "market_data": {symbol: symbol_snapshot},
        "search_queries": {symbol: queries},
        "retrieved_evidence": {symbol: retrieved},
        "ranked_evidence": {symbol: ranked},
        "analysis": {symbol: analysis},
        "report": report,
        "run_meta": {"event_type": event_type},
        "errors": errors,
    }

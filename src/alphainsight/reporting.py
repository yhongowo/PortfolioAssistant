from __future__ import annotations

from datetime import datetime

from alphainsight.models import (
    Alert,
    EvidenceItem,
    MarketSnapshot,
    Portfolio,
    PortfolioAnalytics,
    ReportNarrative,
    SymbolAnalysis,
)


def _pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _money(value: float) -> str:
    return f"{value:,.2f}"


def _optional_money(value: float | None) -> str:
    if value is None:
        return "N/A"
    return _money(value)


def _optional_pct(value: float | None) -> str:
    if value is None:
        return "N/A"
    return _pct(value)


def render_portfolio_report(
    portfolio: Portfolio,
    snapshots: dict[str, MarketSnapshot],
    analytics: PortfolioAnalytics,
    alerts: list[Alert],
    market_errors: dict[str, str] | None = None,
    narrative: ReportNarrative | None = None,
) -> str:
    lines: list[str] = []
    lines.append("# Portfolio Intelligence Report")
    lines.append("")
    lines.append(f"Generated at: {datetime.utcnow().isoformat()}Z")
    lines.append("")

    lines.append("## Portfolio Performance")
    lines.append(f"Estimated daily portfolio return: **{_pct(analytics.estimated_daily_return)}**")
    lines.append(f"Estimated daily P&L: **{_money(analytics.estimated_daily_pnl)}**")
    lines.append(f"Total market value: **{_money(analytics.total_market_value)}**")
    lines.append(f"Total cost basis (known): **{_optional_money(analytics.total_cost_basis)}**")
    lines.append(f"Unrealized P&L (known): **{_optional_money(analytics.unrealized_pnl)}**")
    lines.append(f"Unrealized P&L % (known): **{_optional_pct(analytics.unrealized_pnl_pct)}**")
    lines.append(
        f"Cost basis coverage: **{_pct(analytics.known_cost_basis_weight)}** of market value has average cost"
    )
    lines.append("")

    lines.append("Top contributors:")
    if analytics.top_contributors:
        for symbol, value in analytics.top_contributors:
            lines.append(f"- {symbol}: {_money(value)}")
    else:
        lines.append("- None")

    lines.append("")
    lines.append("Top detractors:")
    if analytics.top_detractors:
        for symbol, value in analytics.top_detractors:
            lines.append(f"- {symbol}: {_money(value)}")
    else:
        lines.append("- None")

    lines.append("")
    lines.append("Sector exposure:")
    if analytics.sector_exposure:
        for sector, weight in analytics.sector_exposure:
            lines.append(f"- {sector}: {_pct(weight)}")
    else:
        lines.append("- None")

    lines.append("")
    lines.append("## Stock-Level Snapshot")
    for asset in portfolio.assets:
        snap = snapshots.get(asset.symbol)
        if snap is None:
            continue
        position_row = next(
            (row for row in analytics.position_rows if row["symbol"] == asset.symbol),
            None,
        )
        lines.append(f"### {asset.symbol}")
        lines.append(f"Shares: {asset.shares:.4f}")
        lines.append(f"Price: {snap.price:.2f}")
        lines.append(f"Daily return: {_pct(snap.daily_return)}")
        lines.append(f"Volume: {int(snap.volume):,}")
        if position_row is not None:
            lines.append(f"Average cost: {_optional_money(position_row.get('average_cost'))}")
            lines.append(f"Market value: {_money(float(position_row['market_value']))}")
            lines.append(f"Cost basis: {_optional_money(position_row.get('cost_basis'))}")
            lines.append(f"Unrealized P&L: {_optional_money(position_row.get('unrealized_pnl'))}")
            lines.append(
                f"Unrealized P&L %: {_optional_pct(position_row.get('unrealized_pnl_pct'))}"
            )
            lines.append(f"Daily P&L: {_money(float(position_row['daily_pnl']))}")
            lines.append(f"Portfolio weight: {_pct(float(position_row['weight']))}")
        lines.append("")

    lines.append("## Triggered Alerts")
    if alerts:
        for alert in alerts:
            lines.append(
                f"- [{alert.severity.upper()}] {alert.symbol} {alert.signal_type}: "
                f"observed={alert.observed_value:.3f}, threshold={alert.threshold:.3f}"
            )
    else:
        lines.append("- No anomalies detected")

    if market_errors:
        lines.append("")
        lines.append("## Data Warnings")
        for symbol, error in market_errors.items():
            lines.append(f"- {symbol}: {error}")

    lines.append("")
    if narrative is not None:
        lines.append("## LLM Summary & Analysis")
        lines.append("")
        lines.append("### Daily Brief")
        lines.append(narrative.daily_brief or "N/A")
        lines.append("")
        lines.append("### Holdings Summary")
        lines.append(narrative.holdings_summary or "N/A")
        lines.append("")
        lines.append("### Risk Commentary")
        lines.append(narrative.risk_commentary or "N/A")
        lines.append("")
        lines.append("### Watchlist")
        if narrative.watchlist:
            for item in narrative.watchlist:
                lines.append(f"- {item}")
        else:
            lines.append("- None")
        lines.append("")

    lines.append("")
    lines.append("## Disclaimer")
    lines.append("Informational purposes only. Not investment advice.")

    return "\n".join(lines)


def render_scan_report(alerts: list[Alert], market_errors: dict[str, str] | None = None) -> str:
    lines: list[str] = ["# Portfolio Anomaly Scan", ""]
    if alerts:
        lines.append("## Alerts")
        for alert in alerts:
            lines.append(
                f"- [{alert.severity.upper()}] {alert.symbol} {alert.signal_type}: "
                f"observed={alert.observed_value:.3f} threshold={alert.threshold:.3f}"
            )
    else:
        lines.append("No anomaly alerts were triggered.")

    if market_errors:
        lines.append("")
        lines.append("## Data Warnings")
        for symbol, error in market_errors.items():
            lines.append(f"- {symbol}: {error}")

    return "\n".join(lines)


def render_explain_report(
    symbol: str,
    event_type: str,
    analysis: SymbolAnalysis,
    evidence: list[EvidenceItem],
) -> str:
    lines: list[str] = [
        f"# Explanation for {symbol}",
        "",
        f"Event classification: **{event_type}**",
        "",
    ]

    if analysis.insufficient_evidence:
        lines.append("## Result")
        lines.append("Insufficient evidence to provide a reliable explanation.")
        return "\n".join(lines)

    lines.append("## Observed movement")
    lines.append(analysis.observed_movement)
    lines.append("")

    lines.append("## High-confidence drivers")
    if analysis.high_confidence_drivers:
        for item in analysis.high_confidence_drivers:
            lines.append(f"- {item}")
    else:
        lines.append("- None")

    lines.append("")
    lines.append("## Possible drivers")
    if analysis.possible_drivers:
        for item in analysis.possible_drivers:
            lines.append(f"- {item}")
    else:
        lines.append("- None")

    lines.append("")
    lines.append("## Supporting evidence")
    if analysis.supporting_evidence:
        for item in analysis.supporting_evidence:
            lines.append(f"- {item}")
    else:
        lines.append("- None")

    lines.append("")
    lines.append("## Risk factors")
    if analysis.risk_factors:
        for item in analysis.risk_factors:
            lines.append(f"- {item}")
    else:
        lines.append("- None")

    lines.append("")
    lines.append("## Upcoming events to watch")
    if analysis.upcoming_events:
        for item in analysis.upcoming_events:
            lines.append(f"- {item}")
    else:
        lines.append("- None")

    lines.append("")
    lines.append("## Evidence citations")
    if evidence:
        for item in evidence:
            ts = item.publish_time.isoformat() if item.publish_time else "unknown_time"
            lines.append(f"- {item.source} ({ts}): [{item.title}]({item.url})")
    else:
        lines.append("- No evidence retrieved")

    return "\n".join(lines)

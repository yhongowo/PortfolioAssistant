from __future__ import annotations

from collections import defaultdict

from alphainsight.models import MarketSnapshot, Portfolio, PortfolioAnalytics


def compute_portfolio_analytics(
    portfolio: Portfolio,
    snapshots: dict[str, MarketSnapshot],
) -> PortfolioAnalytics:
    contribution_values: dict[str, float] = {}
    sector_values: defaultdict[str, float] = defaultdict(float)
    position_rows: list[dict[str, float | str | None]] = []

    total_value = 0.0
    total_pnl = 0.0
    total_cost_basis_known = 0.0
    total_value_with_known_cost = 0.0

    for asset in portfolio.assets:
        snap = snapshots.get(asset.symbol)
        if snap is None:
            continue

        position_value = asset.shares * snap.price
        daily_pnl = position_value * snap.daily_return
        weight = 0.0

        cost_basis: float | None = None
        unrealized_pnl: float | None = None
        unrealized_pnl_pct: float | None = None
        if asset.average_cost is not None:
            cost_basis = asset.shares * asset.average_cost
            unrealized_pnl = position_value - cost_basis
            unrealized_pnl_pct = (unrealized_pnl / cost_basis) if cost_basis else None
            total_cost_basis_known += cost_basis
            total_value_with_known_cost += position_value

        contribution_values[asset.symbol] = daily_pnl
        sector_values[asset.sector or "Unknown"] += position_value

        total_value += position_value
        total_pnl += daily_pnl

        position_rows.append(
            {
                "symbol": asset.symbol,
                "shares": asset.shares,
                "price": snap.price,
                "average_cost": asset.average_cost,
                "market_value": position_value,
                "cost_basis": cost_basis,
                "unrealized_pnl": unrealized_pnl,
                "unrealized_pnl_pct": unrealized_pnl_pct,
                "daily_return": snap.daily_return,
                "daily_pnl": daily_pnl,
                "weight": weight,
            }
        )

    estimated_daily_return = (total_pnl / total_value) if total_value else 0.0

    contributors = sorted(
        [(symbol, value) for symbol, value in contribution_values.items() if value >= 0],
        key=lambda x: x[1],
        reverse=True,
    )[:3]
    detractors = sorted(
        [(symbol, value) for symbol, value in contribution_values.items() if value < 0],
        key=lambda x: x[1],
    )[:3]

    sector_exposure = sorted(
        [
            (sector, (value / total_value) if total_value else 0.0)
            for sector, value in sector_values.items()
        ],
        key=lambda x: x[1],
        reverse=True,
    )

    for row in position_rows:
        row["weight"] = (float(row["market_value"]) / total_value) if total_value else 0.0

    total_cost_basis: float | None = total_cost_basis_known if total_cost_basis_known > 0 else None
    unrealized_pnl: float | None = None
    unrealized_pnl_pct: float | None = None
    known_cost_basis_weight = (total_value_with_known_cost / total_value) if total_value else 0.0
    if total_cost_basis is not None:
        unrealized_pnl = total_value_with_known_cost - total_cost_basis
        unrealized_pnl_pct = (unrealized_pnl / total_cost_basis) if total_cost_basis else None

    return PortfolioAnalytics(
        total_market_value=total_value,
        total_cost_basis=total_cost_basis,
        unrealized_pnl=unrealized_pnl,
        unrealized_pnl_pct=unrealized_pnl_pct,
        known_cost_basis_weight=known_cost_basis_weight,
        estimated_daily_return=estimated_daily_return,
        estimated_daily_pnl=total_pnl,
        top_contributors=contributors,
        top_detractors=detractors,
        sector_exposure=sector_exposure,
        position_rows=position_rows,
    )

from __future__ import annotations

import json
from pathlib import Path

from alphainsight.models import AlertSettings, Asset, Portfolio, PortfolioSettings, ReportProfile


class PortfolioValidationError(ValueError):
    pass


def _as_float(value: object, field: str) -> float:
    try:
        out = float(value)
    except (TypeError, ValueError) as exc:
        raise PortfolioValidationError(f"{field} must be numeric") from exc
    if out <= 0:
        raise PortfolioValidationError(f"{field} must be positive")
    return out


def load_portfolio(path: str | Path) -> Portfolio:
    p = Path(path)
    if not p.exists():
        raise PortfolioValidationError(f"Portfolio file not found: {p}")

    with p.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    if not isinstance(payload, dict):
        raise PortfolioValidationError("Portfolio root must be an object")

    schema_version = str(payload.get("schema_version", "")).strip()
    if not schema_version:
        raise PortfolioValidationError("schema_version is required")

    settings_raw = payload.get("settings", {}) or {}
    alerts_raw = settings_raw.get("alerts", {}) or {}
    report_profile_raw = settings_raw.get("report_profile", {}) or {}

    settings = PortfolioSettings(
        currency=str(settings_raw.get("currency", "USD")).upper(),
        alerts=AlertSettings(
            atr_k=float(alerts_raw.get("atr_k", 2.0)),
            zscore_threshold=float(alerts_raw.get("zscore_threshold", 2.5)),
            volume_spike=float(alerts_raw.get("volume_spike", 1.5)),
        ),
        report_profile=ReportProfile(
            tone=str(report_profile_raw.get("tone", "balanced")).strip() or "balanced",
            detail_level=(
                str(report_profile_raw.get("detail_level", "concise")).strip() or "concise"
            ),
            horizon=str(report_profile_raw.get("horizon", "swing")).strip() or "swing",
            focus_areas=[
                str(x).strip()
                for x in report_profile_raw.get("focus_areas", [])
                if str(x).strip()
            ],
            risk_preference=(
                str(report_profile_raw.get("risk_preference", "moderate")).strip() or "moderate"
            ),
        ),
    )

    assets_raw = payload.get("assets")
    if not isinstance(assets_raw, list) or not assets_raw:
        raise PortfolioValidationError("assets must be a non-empty list")

    assets: list[Asset] = []
    seen_symbols: set[str] = set()
    for idx, item in enumerate(assets_raw):
        if not isinstance(item, dict):
            raise PortfolioValidationError(f"assets[{idx}] must be an object")

        symbol = str(item.get("symbol", "")).strip().upper()
        if not symbol:
            raise PortfolioValidationError(f"assets[{idx}].symbol is required")
        if symbol in seen_symbols:
            raise PortfolioValidationError(f"Duplicate symbol found: {symbol}")
        seen_symbols.add(symbol)

        shares = _as_float(item.get("shares"), f"assets[{idx}].shares")
        average_cost = item.get("average_cost", item.get("entry_price"))
        average_cost_value = (
            _as_float(average_cost, f"assets[{idx}].average_cost")
            if average_cost is not None
            else None
        )

        tags_raw = item.get("tags", [])
        tags: list[str] = []
        if tags_raw:
            if not isinstance(tags_raw, list):
                raise PortfolioValidationError(f"assets[{idx}].tags must be a list")
            tags = [str(tag).strip() for tag in tags_raw if str(tag).strip()]

        assets.append(
            Asset(
                symbol=symbol,
                shares=shares,
                average_cost=average_cost_value,
                sector=str(item.get("sector")).strip() if item.get("sector") else None,
                note=str(item.get("note")).strip() if item.get("note") else None,
                priority=str(item.get("priority")).strip() if item.get("priority") else None,
                tags=tags,
            )
        )

    return Portfolio(schema_version=schema_version, settings=settings, assets=assets)

from __future__ import annotations

import json
import re
from typing import Any

from openai import OpenAI

from alphainsight.models import Alert, MarketSnapshot, Portfolio, PortfolioAnalytics, ReportNarrative


class ReportReasoningError(RuntimeError):
    pass


class PortfolioReportReasoningEngine:
    def __init__(self, api_key: str | None, model: str = "gpt-5.3") -> None:
        self.model = model
        self.client = OpenAI(api_key=api_key) if api_key else None

    @staticmethod
    def _extract_json(text: str) -> dict[str, Any]:
        text = text.strip()
        fence_match = re.search(r"```(?:json)?\\s*(\\{.*\\})\\s*```", text, re.DOTALL)
        if fence_match:
            text = fence_match.group(1)
        return json.loads(text)

    @staticmethod
    def _to_structured_payload(
        portfolio: Portfolio,
        snapshots: dict[str, MarketSnapshot],
        analytics: PortfolioAnalytics,
        alerts: list[Alert],
    ) -> dict[str, Any]:
        return {
            "portfolio_performance": {
                "estimated_daily_return": analytics.estimated_daily_return,
                "estimated_daily_pnl": analytics.estimated_daily_pnl,
                "total_market_value": analytics.total_market_value,
                "total_cost_basis": analytics.total_cost_basis,
                "unrealized_pnl": analytics.unrealized_pnl,
                "unrealized_pnl_pct": analytics.unrealized_pnl_pct,
                "known_cost_basis_weight": analytics.known_cost_basis_weight,
            },
            "top_contributors": analytics.top_contributors,
            "top_detractors": analytics.top_detractors,
            "sector_exposure": analytics.sector_exposure,
            "alerts": [
                {
                    "symbol": a.symbol,
                    "signal_type": a.signal_type,
                    "severity": a.severity,
                    "observed_value": a.observed_value,
                    "threshold": a.threshold,
                }
                for a in alerts
            ],
            "positions": analytics.position_rows,
            "market_snapshot": {
                symbol: {
                    "price": snap.price,
                    "daily_return": snap.daily_return,
                    "daily_high": snap.daily_high,
                    "daily_low": snap.daily_low,
                    "volume": snap.volume,
                }
                for symbol, snap in snapshots.items()
            },
            "profile": {
                "tone": portfolio.settings.report_profile.tone,
                "detail_level": portfolio.settings.report_profile.detail_level,
                "horizon": portfolio.settings.report_profile.horizon,
                "focus_areas": portfolio.settings.report_profile.focus_areas,
                "risk_preference": portfolio.settings.report_profile.risk_preference,
            },
        }

    def summarize(
        self,
        portfolio: Portfolio,
        snapshots: dict[str, MarketSnapshot],
        analytics: PortfolioAnalytics,
        alerts: list[Alert],
    ) -> ReportNarrative | None:
        if self.client is None:
            return None

        structured_payload = self._to_structured_payload(portfolio, snapshots, analytics, alerts)
        system_prompt = (
            "You are an investment reporting assistant. You must only use the provided structured payload. "
            "Do not invent numbers or events. Respond with JSON only using keys: "
            "daily_brief, holdings_summary, risk_commentary, watchlist."
        )
        user_prompt = (
            "Generate a personalized daily portfolio narrative from this payload. "
            "Keep it concise and factual. Use profile preferences.\n"
            f"Payload:\n{json.dumps(structured_payload, ensure_ascii=True)}"
        )

        try:
            response = self.client.responses.create(
                model=self.model,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            parsed = self._extract_json(response.output_text)
        except Exception as exc:  # noqa: BLE001
            raise ReportReasoningError(f"Portfolio report reasoning failed: {exc}") from exc

        watchlist = parsed.get("watchlist", [])
        if not isinstance(watchlist, list):
            watchlist = []

        return ReportNarrative(
            daily_brief=str(parsed.get("daily_brief", "")).strip(),
            holdings_summary=str(parsed.get("holdings_summary", "")).strip(),
            risk_commentary=str(parsed.get("risk_commentary", "")).strip(),
            watchlist=[str(x).strip() for x in watchlist if str(x).strip()],
        )

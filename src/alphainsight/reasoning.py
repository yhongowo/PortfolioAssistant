from __future__ import annotations

import json
import re
from typing import Any

from openai import OpenAI

from alphainsight.models import EvidenceItem, MarketSnapshot, SymbolAnalysis


class ReasoningError(RuntimeError):
    pass


class OpenAIReasoningEngine:
    def __init__(self, api_key: str | None, model: str = "gpt-5.3") -> None:
        self.model = model
        self.client = OpenAI(api_key=api_key) if api_key else None

    @staticmethod
    def _extract_json(text: str) -> dict[str, Any]:
        text = text.strip()
        fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
        if fence_match:
            text = fence_match.group(1)
        return json.loads(text)

    def analyze(
        self,
        symbol: str,
        snapshot: MarketSnapshot,
        event_type: str,
        evidence: list[EvidenceItem],
    ) -> SymbolAnalysis:
        if not evidence:
            return SymbolAnalysis(
                symbol=symbol,
                observed_movement=(
                    f"{symbol} moved {snapshot.daily_return * 100:.2f}% on {snapshot.as_of.isoformat()} "
                    "but no reliable evidence was retrieved."
                ),
                high_confidence_drivers=[],
                possible_drivers=[],
                supporting_evidence=[],
                risk_factors=[],
                upcoming_events=[],
                insufficient_evidence=True,
            )

        if self.client is None:
            return SymbolAnalysis(
                symbol=symbol,
                observed_movement=(
                    f"{symbol} moved {snapshot.daily_return * 100:.2f}% on {snapshot.as_of.isoformat()} "
                    "but reasoning is unavailable without OPENAI_API_KEY."
                ),
                high_confidence_drivers=[],
                possible_drivers=[],
                supporting_evidence=[],
                risk_factors=[],
                upcoming_events=[],
                insufficient_evidence=True,
            )

        evidence_block = "\n".join(
            [
                (
                    f"[{idx + 1}] title={item.title}; source={item.source}; "
                    f"published={item.publish_time.isoformat() if item.publish_time else 'unknown'}; "
                    f"url={item.url}; summary={item.summary}"
                )
                for idx, item in enumerate(evidence)
            ]
        )

        system_prompt = (
            "You are a cautious financial analysis assistant. "
            "Only infer causes from provided evidence. "
            "If evidence is weak, clearly say so. "
            "Respond in JSON only with keys: "
            "observed_movement, high_confidence_drivers, possible_drivers, "
            "supporting_evidence, risk_factors, upcoming_events, insufficient_evidence."
        )
        user_prompt = (
            f"Symbol: {symbol}\n"
            f"Event type: {event_type}\n"
            f"Observed daily return: {snapshot.daily_return:.6f}\n"
            "Evidence:\n"
            f"{evidence_block}\n"
            "Rules:\n"
            "1) Cite evidence references as [n] in supporting_evidence items.\n"
            "2) Never mention information not present in evidence.\n"
            "3) Keep each bullet concise."
        )

        try:
            response = self.client.responses.create(
                model=self.model,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            payload = self._extract_json(response.output_text)
        except Exception as exc:  # noqa: BLE001
            raise ReasoningError(f"LLM reasoning failed: {exc}") from exc

        return SymbolAnalysis(
            symbol=symbol,
            observed_movement=str(payload.get("observed_movement", "")).strip(),
            high_confidence_drivers=[str(x) for x in payload.get("high_confidence_drivers", [])],
            possible_drivers=[str(x) for x in payload.get("possible_drivers", [])],
            supporting_evidence=[str(x) for x in payload.get("supporting_evidence", [])],
            risk_factors=[str(x) for x in payload.get("risk_factors", [])],
            upcoming_events=[str(x) for x in payload.get("upcoming_events", [])],
            insufficient_evidence=bool(payload.get("insufficient_evidence", False)),
        )

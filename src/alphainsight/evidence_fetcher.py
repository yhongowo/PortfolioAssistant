from __future__ import annotations

from datetime import datetime

import requests
from dateutil import parser as date_parser

from alphainsight.models import EvidenceItem


class EvidenceFetchError(RuntimeError):
    pass


class TavilyEvidenceFetcher:
    def __init__(
        self,
        api_key: str | None,
        *,
        endpoint: str = "https://api.tavily.com/search",
        timeout_seconds: int = 20,
        max_results_per_query: int = 5,
    ) -> None:
        self.api_key = api_key
        self.endpoint = endpoint
        self.timeout_seconds = timeout_seconds
        self.max_results_per_query = max_results_per_query

    @staticmethod
    def _parse_time(value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            return date_parser.parse(value)
        except (ValueError, TypeError, OverflowError):
            return None

    def fetch(self, symbol: str, queries: list[str]) -> list[EvidenceItem]:
        if not self.api_key:
            return []

        session = requests.Session()
        all_items: list[EvidenceItem] = []
        seen_urls: set[str] = set()

        for query in queries:
            payload = {
                "api_key": self.api_key,
                "query": query,
                "max_results": self.max_results_per_query,
                "search_depth": "advanced",
                "include_answer": False,
                "include_raw_content": False,
            }
            try:
                resp = session.post(self.endpoint, json=payload, timeout=self.timeout_seconds)
                resp.raise_for_status()
            except requests.RequestException as exc:
                raise EvidenceFetchError(
                    f"Tavily request failed for query '{query}': {exc}"
                ) from exc

            body = resp.json()
            results = body.get("results", [])
            for result in results:
                url = str(result.get("url", "")).strip()
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)

                all_items.append(
                    EvidenceItem(
                        symbol=symbol,
                        title=str(result.get("title", "")).strip() or "Untitled",
                        source=str(result.get("source", "unknown")).strip() or "unknown",
                        publish_time=self._parse_time(
                            result.get("published_date") or result.get("published")
                        ),
                        summary=str(result.get("content", "")).strip(),
                        url=url,
                        query=query,
                    )
                )

        return all_items

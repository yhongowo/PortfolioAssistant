from __future__ import annotations

import math
import re
from datetime import datetime, timezone

from alphainsight.models import EvidenceItem

SOURCE_PRIOR = {
    "reuters": 1.0,
    "bloomberg": 0.95,
    "wsj": 0.9,
    "ft": 0.9,
    "cnbc": 0.85,
    "marketwatch": 0.8,
    "seekingalpha": 0.7,
    "yahoo finance": 0.7,
}

EVENT_KEYWORDS = {
    "earnings": 0.15,
    "guidance": 0.12,
    "upgrade": 0.08,
    "downgrade": 0.08,
    "investigation": 0.1,
    "sec": 0.06,
    "forecast": 0.08,
    "merger": 0.08,
}


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.lower()).strip()


def _source_score(source: str) -> float:
    s = source.lower()
    for key, score in SOURCE_PRIOR.items():
        if key in s:
            return score
    return 0.5


def _recency_score(publish_time: datetime | None, now: datetime) -> float:
    if publish_time is None:
        return 0.2
    if publish_time.tzinfo is None:
        publish_time = publish_time.replace(tzinfo=timezone.utc)
    age_hours = max((now - publish_time).total_seconds() / 3600.0, 0.0)
    half_life_hours = 36.0
    return math.exp(-math.log(2) * age_hours / half_life_hours)


def _relevance_score(item: EvidenceItem, symbol: str) -> float:
    combined = _normalize_text(f"{item.title} {item.summary} {item.query}")
    score = 0.0
    if symbol.lower() in combined:
        score += 0.35

    query_terms = set(_normalize_text(item.query).split())
    content_terms = set(combined.split())
    overlap = len(query_terms.intersection(content_terms))
    score += min(overlap / max(len(query_terms), 1), 1.0) * 0.4

    for keyword, boost in EVENT_KEYWORDS.items():
        if keyword in combined:
            score += boost

    return min(score, 1.0)


def rank_evidence(symbol: str, items: list[EvidenceItem], top_k: int = 5) -> list[EvidenceItem]:
    now = datetime.now(timezone.utc)
    seen_titles: set[str] = set()

    scored: list[EvidenceItem] = []
    for item in items:
        recency = _recency_score(item.publish_time, now)
        source = _source_score(item.source)
        relevance = _relevance_score(item, symbol)

        dedup_penalty = 0.0
        title_norm = _normalize_text(item.title)
        if title_norm in seen_titles:
            dedup_penalty = 0.25
        seen_titles.add(title_norm)

        score = (0.4 * recency) + (0.3 * source) + (0.3 * relevance) - dedup_penalty
        item.score = round(score, 5)
        scored.append(item)

    scored.sort(key=lambda i: i.score, reverse=True)
    return scored[:top_k]

from __future__ import annotations

from alphainsight.event_classifier import EventType

BASE_TEMPLATES = [
    "{symbol} earnings news",
    "{company} analyst upgrade downgrade",
    "{company} guidance update",
    "{company} regulatory investigation",
]

EVENT_TEMPLATES: dict[EventType, list[str]] = {
    "MARKET_WIDE": [
        "{symbol} movement linked to S&P 500 market selloff",
        "macro news impacting {company} today",
    ],
    "SECTOR_MOVE": [
        "{company} {sector} sector news",
        "{sector} ETF drivers affecting {company}",
    ],
    "SINGLE_STOCK": [
        "{company} company specific catalyst today",
        "{company} filing announcement",
    ],
    "UNKNOWN": [
        "{company} stock movement explanation",
    ],
}


def _company_alias(symbol: str) -> str:
    return {
        "NVDA": "Nvidia",
        "TSLA": "Tesla",
        "AAPL": "Apple",
        "MSFT": "Microsoft",
        "META": "Meta",
    }.get(symbol.upper(), symbol.upper())


def plan_queries(symbol: str, event_type: EventType, sector: str | None = None) -> list[str]:
    company = _company_alias(symbol)
    template_context = {
        "symbol": symbol.upper(),
        "company": company,
        "sector": sector or "industry",
    }

    queries = [t.format(**template_context) for t in BASE_TEMPLATES]
    queries.extend([t.format(**template_context) for t in EVENT_TEMPLATES[event_type]])

    deduped: list[str] = []
    seen: set[str] = set()
    for query in queries:
        key = query.lower().strip()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(query)
    return deduped

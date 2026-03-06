from __future__ import annotations

from datetime import datetime, timedelta, timezone

from alphainsight.evidence_ranker import rank_evidence
from alphainsight.models import EvidenceItem


def test_rank_evidence_deterministic_order():
    now = datetime.now(timezone.utc)
    items = [
        EvidenceItem(
            symbol="NVDA",
            title="Nvidia earnings beat estimates",
            source="Reuters",
            publish_time=now - timedelta(hours=2),
            summary="Nvidia posted strong earnings and raised guidance",
            url="https://example.com/r1",
            query="NVDA earnings news",
        ),
        EvidenceItem(
            symbol="NVDA",
            title="Nvidia rumor post",
            source="Unknown Blog",
            publish_time=now - timedelta(hours=3),
            summary="Speculative commentary",
            url="https://example.com/r2",
            query="NVDA earnings news",
        ),
        EvidenceItem(
            symbol="NVDA",
            title="Semiconductor sector jumps",
            source="CNBC",
            publish_time=now - timedelta(hours=12),
            summary="Semiconductor names rose after forecast updates",
            url="https://example.com/r3",
            query="Nvidia semiconductor industry news",
        ),
    ]

    ranked = rank_evidence("NVDA", items, top_k=3)

    assert len(ranked) == 3
    assert ranked[0].source == "Reuters"
    assert ranked[0].score >= ranked[1].score >= ranked[2].score

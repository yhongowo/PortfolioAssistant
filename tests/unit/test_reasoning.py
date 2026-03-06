from __future__ import annotations

from datetime import date

import pandas as pd

from alphainsight.models import MarketSnapshot
from alphainsight.reasoning import OpenAIReasoningEngine


def test_reasoning_without_evidence_marks_insufficient():
    history = pd.DataFrame(
        [
            {"Open": 100, "High": 101, "Low": 99, "Close": 100, "Volume": 1000},
            {"Open": 102, "High": 103, "Low": 100, "Close": 102, "Volume": 1500},
        ],
        index=pd.date_range("2025-01-01", periods=2, freq="D"),
    )
    snapshot = MarketSnapshot(
        symbol="NVDA",
        as_of=date(2025, 1, 2),
        price=102.0,
        prev_close=100.0,
        daily_return=0.02,
        daily_high=103.0,
        daily_low=100.0,
        volume=1500.0,
        history=history,
    )

    engine = OpenAIReasoningEngine(api_key=None)
    result = engine.analyze("NVDA", snapshot, "SINGLE_STOCK", evidence=[])

    assert result.insufficient_evidence is True

from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.fixture()
def sample_portfolio_path(tmp_path: Path) -> Path:
    payload = {
        "schema_version": "1.0",
        "settings": {
            "currency": "USD",
            "alerts": {"atr_k": 2.0, "zscore_threshold": 2.5, "volume_spike": 1.5},
        },
        "assets": [
            {"symbol": "NVDA", "shares": 10, "average_cost": 600.0, "sector": "Technology"},
            {"symbol": "TSLA", "shares": 5, "average_cost": 220.0, "sector": "Consumer Cyclical"},
        ],
    }
    path = tmp_path / "portfolio.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path

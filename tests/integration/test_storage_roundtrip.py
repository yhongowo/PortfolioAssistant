from __future__ import annotations

from datetime import datetime, timezone

from alphainsight.models import Alert, EvidenceItem
from alphainsight.storage import SQLiteStorage


def test_storage_roundtrip(tmp_path):
    db_path = tmp_path / "test.db"
    storage = SQLiteStorage(db_path)
    storage.initialize()

    run_id = storage.create_run("report")
    storage.save_alerts(
        run_id,
        [
            Alert(
                symbol="NVDA",
                signal_type="RETURN_ZSCORE",
                threshold=2.5,
                observed_value=3.1,
                severity="high",
                metadata={"z": 3.1},
            )
        ],
    )
    evidence_ids = storage.save_evidence(
        run_id,
        "NVDA",
        [
            EvidenceItem(
                symbol="NVDA",
                title="Nvidia earnings beat",
                source="Reuters",
                publish_time=datetime.now(timezone.utc),
                summary="Summary",
                url="https://example.com/a",
                query="NVDA earnings news",
                score=0.9,
            )
        ],
    )
    report_id = storage.save_report(run_id, "# Demo")
    storage.save_evidence_usage(run_id, report_id, evidence_ids, "NVDA")
    storage.finalize_run(run_id, "success")

    payload = storage.load_run(run_id)

    assert payload["run"]["status"] == "success"
    assert len(payload["alerts"]) == 1
    assert len(payload["evidence"]) == 1
    assert payload["report"]["generated_markdown"] == "# Demo"

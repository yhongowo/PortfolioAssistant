from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from alphainsight.models import Alert, EvidenceItem


class StorageError(RuntimeError):
    pass


class SQLiteStorage:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    @contextmanager
    def _connect(self) -> Any:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    trigger_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    error_message TEXT
                );

                CREATE TABLE IF NOT EXISTS alerts (
                    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    symbol TEXT NOT NULL,
                    signal_type TEXT NOT NULL,
                    threshold REAL NOT NULL,
                    observed_value REAL NOT NULL,
                    severity TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    FOREIGN KEY(run_id) REFERENCES runs(run_id)
                );

                CREATE TABLE IF NOT EXISTS evidence (
                    evidence_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    symbol TEXT NOT NULL,
                    title TEXT NOT NULL,
                    source TEXT NOT NULL,
                    publish_time TEXT,
                    relevance_score REAL NOT NULL,
                    url TEXT NOT NULL,
                    snippet TEXT,
                    FOREIGN KEY(run_id) REFERENCES runs(run_id)
                );

                CREATE TABLE IF NOT EXISTS reports (
                    report_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    generated_markdown TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(run_id) REFERENCES runs(run_id)
                );

                CREATE TABLE IF NOT EXISTS evidence_usage (
                    usage_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    report_id INTEGER NOT NULL,
                    evidence_id INTEGER NOT NULL,
                    symbol TEXT NOT NULL,
                    FOREIGN KEY(run_id) REFERENCES runs(run_id),
                    FOREIGN KEY(report_id) REFERENCES reports(report_id),
                    FOREIGN KEY(evidence_id) REFERENCES evidence(evidence_id)
                );
                """
            )

    def create_run(self, trigger_type: str) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO runs(timestamp, trigger_type, status, error_message) VALUES(?, ?, ?, ?)",
                (now, trigger_type, "running", None),
            )
            return int(cursor.lastrowid)

    def finalize_run(self, run_id: int, status: str, error_message: str | None = None) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE runs SET status = ?, error_message = ? WHERE run_id = ?",
                (status, error_message, run_id),
            )

    def save_alerts(self, run_id: int, alerts: list[Alert]) -> None:
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO alerts(run_id, symbol, signal_type, threshold, observed_value, severity, metadata_json)
                VALUES(?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        run_id,
                        a.symbol,
                        a.signal_type,
                        a.threshold,
                        a.observed_value,
                        a.severity,
                        json.dumps(a.metadata),
                    )
                    for a in alerts
                ],
            )

    def save_evidence(self, run_id: int, symbol: str, evidence: list[EvidenceItem]) -> list[int]:
        ids: list[int] = []
        with self._connect() as conn:
            for item in evidence:
                cursor = conn.execute(
                    """
                    INSERT INTO evidence(run_id, symbol, title, source, publish_time, relevance_score, url, snippet)
                    VALUES(?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        run_id,
                        symbol,
                        item.title,
                        item.source,
                        item.publish_time.isoformat() if item.publish_time else None,
                        item.score,
                        item.url,
                        item.summary,
                    ),
                )
                ids.append(int(cursor.lastrowid))
        return ids

    def save_report(self, run_id: int, markdown: str) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO reports(run_id, generated_markdown, created_at) VALUES(?, ?, ?)",
                (run_id, markdown, now),
            )
            return int(cursor.lastrowid)

    def save_evidence_usage(
        self,
        run_id: int,
        report_id: int,
        evidence_ids: list[int],
        symbol: str,
    ) -> None:
        if not evidence_ids:
            return
        with self._connect() as conn:
            conn.executemany(
                "INSERT INTO evidence_usage(run_id, report_id, evidence_id, symbol) VALUES(?, ?, ?, ?)",
                [(run_id, report_id, evidence_id, symbol) for evidence_id in evidence_ids],
            )

    def load_run(self, run_id: int) -> dict[str, Any]:
        with self._connect() as conn:
            run = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
            if run is None:
                raise StorageError(f"Run {run_id} not found")

            alerts = conn.execute("SELECT * FROM alerts WHERE run_id = ?", (run_id,)).fetchall()
            evidence = conn.execute("SELECT * FROM evidence WHERE run_id = ?", (run_id,)).fetchall()
            report = conn.execute(
                "SELECT * FROM reports WHERE run_id = ? ORDER BY report_id DESC LIMIT 1",
                (run_id,),
            ).fetchone()

        return {
            "run": dict(run),
            "alerts": [dict(x) for x in alerts],
            "evidence": [dict(x) for x in evidence],
            "report": dict(report) if report else None,
        }

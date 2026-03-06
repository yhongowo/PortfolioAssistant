from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv_file(path: Path) -> None:
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(slots=True)
class AppConfig:
    openai_api_key: str | None
    openai_model: str
    openai_report_model: str
    tavily_api_key: str | None
    db_path: Path
    top_evidence: int

    @classmethod
    def from_env(cls) -> AppConfig:
        _load_dotenv_file(Path(".env"))
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-5.3"),
            openai_report_model=os.getenv(
                "OPENAI_REPORT_MODEL", os.getenv("OPENAI_MODEL", "gpt-5.3")
            ),
            tavily_api_key=os.getenv("TAVILY_API_KEY"),
            db_path=Path(os.getenv("ALPHA_DB_PATH", ".alphainsight/alphainsight.db")),
            top_evidence=int(os.getenv("ALPHA_TOP_EVIDENCE", "5")),
        )

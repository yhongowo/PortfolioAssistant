from __future__ import annotations

from alphainsight.config import AppConfig


def test_from_env_loads_dotenv(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text(
        "OPENAI_API_KEY=dotenv-openai\n"
        "OPENAI_MODEL=gpt-4.1-mini\n"
        "OPENAI_REPORT_MODEL=gpt-4.1-mini\n"
        "TAVILY_API_KEY=dotenv-tavily\n",
        encoding="utf-8",
    )

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.delenv("OPENAI_REPORT_MODEL", raising=False)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    config = AppConfig.from_env()

    assert config.openai_api_key == "dotenv-openai"
    assert config.openai_model == "gpt-4.1-mini"
    assert config.openai_report_model == "gpt-4.1-mini"
    assert config.tavily_api_key == "dotenv-tavily"

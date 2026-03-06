from __future__ import annotations

from datetime import datetime, timezone

from typer.testing import CliRunner

from alphainsight.cli import app
from alphainsight.models import EvidenceItem


def test_cli_explain_and_replay(monkeypatch, sample_portfolio_path, tmp_path):
    runner = CliRunner()
    monkeypatch.chdir(tmp_path)

    def fake_explain_pipeline(portfolio, symbol, services, as_of, top_k):
        return {
            "report": "# Explanation for NVDA\n\nReasoned summary",
            "ranked_evidence": {
                "NVDA": [
                    EvidenceItem(
                        symbol="NVDA",
                        title="Nvidia earnings beat",
                        source="Reuters",
                        publish_time=datetime.now(timezone.utc),
                        summary="Company raised guidance",
                        url="https://example.com/e1",
                        query="NVDA earnings news",
                        score=0.91,
                    )
                ]
            },
        }

    monkeypatch.setenv("ALPHA_DB_PATH", str(tmp_path / "alpha.db"))
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("TAVILY_API_KEY", "test-tavily-key")
    monkeypatch.setattr("alphainsight.cli.run_explain_pipeline", fake_explain_pipeline)

    explain_result = runner.invoke(
        app,
        ["explain", "NVDA", "--portfolio", str(sample_portfolio_path)],
    )
    assert explain_result.exit_code == 0
    assert "Explanation for NVDA" in explain_result.stdout

    replay_result = runner.invoke(app, ["replay", "1"])
    assert replay_result.exit_code == 0
    assert "trigger=explain" in replay_result.stdout
    assert "Reasoned summary" in replay_result.stdout


def test_explain_fails_without_required_keys(monkeypatch, sample_portfolio_path, tmp_path):
    runner = CliRunner()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ALPHA_DB_PATH", str(tmp_path / "alpha.db"))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    result = runner.invoke(app, ["explain", "NVDA", "--portfolio", str(sample_portfolio_path)])
    assert result.exit_code == 1
    assert "TAVILY_API_KEY is missing" in result.stdout

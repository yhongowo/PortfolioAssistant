from __future__ import annotations

from datetime import date

from typer.testing import CliRunner

from alphainsight.cli import app
from alphainsight.models import Alert


def test_cli_report_and_scan(monkeypatch, sample_portfolio_path, tmp_path):
    runner = CliRunner()
    monkeypatch.chdir(tmp_path)

    def fake_pipeline(portfolio, services, as_of):
        return {
            "report": "# Portfolio Intelligence Report\n\nBody",
            "alerts": [
                Alert("NVDA", "RETURN_ZSCORE", 2.5, 3.0, "high", {}),
                Alert("TSLA", "VOLUME_SPIKE", 1.5, 1.6, "low", {}),
            ],
            "signals": {},
            "errors": {},
        }

    monkeypatch.setenv("ALPHA_DB_PATH", str(tmp_path / "alpha.db"))
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setattr("alphainsight.cli.run_report_pipeline", fake_pipeline)

    report_result = runner.invoke(
        app,
        ["report", "--portfolio", str(sample_portfolio_path), "--as-of", str(date(2025, 1, 2))],
    )
    assert report_result.exit_code == 0
    assert "Portfolio Intelligence Report" in report_result.stdout

    scan_result = runner.invoke(
        app,
        [
            "scan",
            "--portfolio",
            str(sample_portfolio_path),
            "--min-severity",
            "medium",
        ],
    )
    assert scan_result.exit_code == 0
    assert "NVDA" in scan_result.stdout
    assert "TSLA" not in scan_result.stdout


def test_report_fails_without_openai_when_llm_summary_enabled(
    monkeypatch, sample_portfolio_path, tmp_path
):
    runner = CliRunner()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ALPHA_DB_PATH", str(tmp_path / "alpha.db"))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    result = runner.invoke(app, ["report", "--portfolio", str(sample_portfolio_path)])
    assert result.exit_code == 1
    assert "OPENAI_API_KEY is missing" in result.stdout


def test_report_allows_deterministic_mode_without_openai(monkeypatch, sample_portfolio_path, tmp_path):
    runner = CliRunner()
    monkeypatch.chdir(tmp_path)

    def fake_pipeline(portfolio, services, as_of):
        return {
            "report": "# Portfolio Intelligence Report\\n\\nBody",
            "alerts": [],
            "signals": {},
            "errors": {},
        }

    monkeypatch.setenv("ALPHA_DB_PATH", str(tmp_path / "alpha.db"))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr("alphainsight.cli.run_report_pipeline", fake_pipeline)

    result = runner.invoke(
        app,
        ["report", "--portfolio", str(sample_portfolio_path), "--no-llm-summary"],
    )
    assert result.exit_code == 0

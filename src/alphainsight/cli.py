from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from alphainsight.config import AppConfig
from alphainsight.evidence_fetcher import EvidenceFetchError, TavilyEvidenceFetcher
from alphainsight.graph.nodes import GraphServices, run_explain_pipeline, run_report_pipeline
from alphainsight.market_data import MarketDataEngine
from alphainsight.portfolio_loader import PortfolioValidationError, load_portfolio
from alphainsight.reasoning import OpenAIReasoningEngine, ReasoningError
from alphainsight.report_reasoning import PortfolioReportReasoningEngine
from alphainsight.reporting import render_scan_report
from alphainsight.storage import SQLiteStorage, StorageError

app = typer.Typer(add_completion=False, help="AlphaInsight trading assistant CLI")
console = Console()


def _parse_as_of(as_of: str | None) -> date | None:
    if as_of is None:
        return None
    try:
        return date.fromisoformat(as_of)
    except ValueError as exc:
        raise typer.BadParameter("--as-of must use YYYY-MM-DD") from exc


def _build_services(config: AppConfig) -> GraphServices:
    return _build_services_with_options(config, enable_report_llm=True)


def _build_services_with_options(config: AppConfig, *, enable_report_llm: bool) -> GraphServices:
    return GraphServices(
        market_data=MarketDataEngine(),
        evidence_fetcher=TavilyEvidenceFetcher(api_key=config.tavily_api_key),
        reasoning=OpenAIReasoningEngine(api_key=config.openai_api_key, model=config.openai_model),
        report_reasoning=(
            PortfolioReportReasoningEngine(
                api_key=config.openai_api_key,
                model=config.openai_report_model,
            )
            if enable_report_llm
            else None
        ),
    )


def _write_output(output: Path | None, markdown: str) -> None:
    if output is None:
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(markdown, encoding="utf-8")


def _show_signal_debug(state: dict[str, object]) -> None:
    signals = state.get("signals") or {}
    if not isinstance(signals, dict) or not signals:
        return

    table = Table(title="Signal Debug")
    table.add_column("Symbol")
    table.add_column("ATR14", justify="right")
    table.add_column("ATR Ratio", justify="right")
    table.add_column("ZScore", justify="right")
    table.add_column("Volume Ratio", justify="right")
    table.add_column("Triggers")

    for symbol, metric in signals.items():
        trigger_flags = []
        if metric.atr_trigger:
            trigger_flags.append("ATR")
        if metric.zscore_trigger:
            trigger_flags.append("Z")
        if metric.volume_trigger:
            trigger_flags.append("VOL")
        table.add_row(
            symbol,
            f"{metric.atr_14:.4f}",
            f"{metric.atr_ratio:.2f}",
            f"{metric.return_zscore:.2f}",
            f"{metric.volume_ratio:.2f}",
            ",".join(trigger_flags) if trigger_flags else "none",
        )

    console.print(table)


def _show_explain_debug(state: dict[str, object]) -> None:
    queries = state.get("search_queries") or {}
    ranked = state.get("ranked_evidence") or {}

    if isinstance(queries, dict):
        for symbol, items in queries.items():
            console.print(f"\n[bold]Queries for {symbol}[/bold]")
            for q in items:
                console.print(f"- {q}")

    if isinstance(ranked, dict):
        for symbol, items in ranked.items():
            table = Table(title=f"Ranked Evidence ({symbol})")
            table.add_column("Score", justify="right")
            table.add_column("Source")
            table.add_column("Title")
            for item in items:
                table.add_row(f"{item.score:.3f}", item.source, item.title)
            console.print(table)


def _show_report_narrative_debug(state: dict[str, object]) -> None:
    narrative = state.get("report_narrative")
    if narrative is None:
        console.print("\n[bold]Report Narrative[/bold]\n- unavailable (no API key or generation failed)")
        return
    console.print("\n[bold]Report Narrative[/bold]")
    console.print(f"- Daily brief: {narrative.daily_brief}")
    console.print(f"- Holdings summary: {narrative.holdings_summary}")
    console.print(f"- Risk commentary: {narrative.risk_commentary}")
    if narrative.watchlist:
        console.print(f"- Watchlist: {', '.join(narrative.watchlist)}")
    else:
        console.print("- Watchlist: none")


def _show_provider_diagnostics(config: AppConfig) -> None:
    console.print("\n[bold]Provider Diagnostics[/bold]")
    console.print(f"- OPENAI_API_KEY: {'set' if config.openai_api_key else 'missing'}")
    console.print(f"- TAVILY_API_KEY: {'set' if config.tavily_api_key else 'missing'}")
    console.print(f"- OPENAI_MODEL: {config.openai_model}")
    console.print(f"- OPENAI_REPORT_MODEL: {config.openai_report_model}")


@app.command()
def report(
    portfolio: Path = typer.Option(..., "--portfolio", help="Portfolio JSON path"),
    as_of: str | None = typer.Option(None, "--as-of", help="As-of date in YYYY-MM-DD"),
    llm_summary: bool = typer.Option(
        True,
        "--llm-summary/--no-llm-summary",
        help="Enable/disable LLM narrative sections in daily report",
    ),
    output: Path | None = typer.Option(None, "--output", help="Optional markdown output file"),
    debug: bool = typer.Option(False, "--debug", help="Print debug details"),
) -> None:
    """Generate a daily portfolio intelligence report."""
    run_id: int | None = None
    config = AppConfig.from_env()
    storage = SQLiteStorage(config.db_path)
    storage.initialize()
    if llm_summary and not config.openai_api_key:
        console.print(
            "[red]report failed:[/red] --llm-summary requested but OPENAI_API_KEY is missing."
        )
        console.print("Use --no-llm-summary for deterministic-only report.")
        raise typer.Exit(code=1)

    try:
        run_id = storage.create_run("report")
        portfolio_data = load_portfolio(portfolio)
        state = run_report_pipeline(
            portfolio_data,
            _build_services_with_options(config, enable_report_llm=llm_summary),
            _parse_as_of(as_of),
        )
        markdown = state["report"]

        storage.save_alerts(run_id, state["alerts"])
        report_id = storage.save_report(run_id, markdown)
        storage.finalize_run(run_id, "success")

        console.print(markdown)
        _write_output(output, markdown)
        console.print(f"\nRun ID: {run_id} | Report ID: {report_id}")
        if debug:
            _show_signal_debug(state)
            _show_report_narrative_debug(state)
            _show_provider_diagnostics(config)
    except (PortfolioValidationError, RuntimeError, StorageError) as exc:
        if run_id is not None:
            storage.finalize_run(run_id, "failed", str(exc))
        console.print(f"[red]report failed:[/red] {exc}")
        raise typer.Exit(code=1) from exc


@app.command()
def scan(
    portfolio: Path = typer.Option(..., "--portfolio", help="Portfolio JSON path"),
    as_of: str | None = typer.Option(None, "--as-of", help="As-of date in YYYY-MM-DD"),
    min_severity: str = typer.Option("low", "--min-severity", help="low|medium|high"),
    output: Path | None = typer.Option(None, "--output", help="Optional markdown output file"),
    debug: bool = typer.Option(False, "--debug", help="Print debug details"),
) -> None:
    """Scan holdings for anomaly signals."""
    if min_severity not in {"low", "medium", "high"}:
        raise typer.BadParameter("--min-severity must be one of low|medium|high")

    rank = {"low": 0, "medium": 1, "high": 2}
    run_id: int | None = None
    config = AppConfig.from_env()
    storage = SQLiteStorage(config.db_path)
    storage.initialize()

    try:
        run_id = storage.create_run("scan")
        portfolio_data = load_portfolio(portfolio)
        state = run_report_pipeline(portfolio_data, _build_services(config), _parse_as_of(as_of))
        filtered_alerts = [a for a in state["alerts"] if rank[a.severity] >= rank[min_severity]]

        markdown = render_scan_report(filtered_alerts, state.get("errors"))
        storage.save_alerts(run_id, filtered_alerts)
        report_id = storage.save_report(run_id, markdown)
        storage.finalize_run(run_id, "success")

        console.print(markdown)
        _write_output(output, markdown)
        console.print(f"\nRun ID: {run_id} | Report ID: {report_id}")
        if debug:
            _show_signal_debug(state)
    except (PortfolioValidationError, RuntimeError, StorageError) as exc:
        if run_id is not None:
            storage.finalize_run(run_id, "failed", str(exc))
        console.print(f"[red]scan failed:[/red] {exc}")
        raise typer.Exit(code=1) from exc


@app.command()
def explain(
    symbol: str = typer.Argument(..., help="Ticker symbol"),
    portfolio: Path = typer.Option(..., "--portfolio", help="Portfolio JSON path"),
    as_of: str | None = typer.Option(None, "--as-of", help="As-of date in YYYY-MM-DD"),
    top_k: int = typer.Option(5, "--top-k", min=1, max=10, help="Top ranked evidence to use"),
    output: Path | None = typer.Option(None, "--output", help="Optional markdown output file"),
    debug: bool = typer.Option(False, "--debug", help="Print debug details"),
) -> None:
    """Explain a stock move using ranked evidence and LLM reasoning."""
    run_id: int | None = None
    config = AppConfig.from_env()
    storage = SQLiteStorage(config.db_path)
    storage.initialize()
    if not config.tavily_api_key:
        console.print("[red]explain failed:[/red] TAVILY_API_KEY is missing.")
        console.print("Financial news retrieval requires Tavily credentials.")
        raise typer.Exit(code=1)
    if not config.openai_api_key:
        console.print("[red]explain failed:[/red] OPENAI_API_KEY is missing.")
        console.print("LLM reasoning requires OpenAI credentials.")
        raise typer.Exit(code=1)

    try:
        run_id = storage.create_run("explain")
        portfolio_data = load_portfolio(portfolio)
        state = run_explain_pipeline(
            portfolio=portfolio_data,
            symbol=symbol,
            services=_build_services(config),
            as_of=_parse_as_of(as_of),
            top_k=top_k,
        )

        markdown = state["report"]
        ranked = state.get("ranked_evidence", {}).get(symbol.upper(), [])
        evidence_ids = storage.save_evidence(run_id, symbol.upper(), ranked)
        report_id = storage.save_report(run_id, markdown)
        storage.save_evidence_usage(run_id, report_id, evidence_ids, symbol.upper())
        storage.finalize_run(run_id, "success")

        console.print(markdown)
        _write_output(output, markdown)
        console.print(f"\nRun ID: {run_id} | Report ID: {report_id}")
        if debug:
            _show_explain_debug(state)
            _show_provider_diagnostics(config)
    except (
        PortfolioValidationError,
        RuntimeError,
        EvidenceFetchError,
        ReasoningError,
        StorageError,
    ) as exc:
        if run_id is not None:
            storage.finalize_run(run_id, "failed", str(exc))
        console.print(f"[red]explain failed:[/red] {exc}")
        raise typer.Exit(code=1) from exc


@app.command()
def replay(
    run_id: int = typer.Argument(..., help="Run ID"),
    debug: bool = typer.Option(False, "--debug", help="Print persisted alerts and evidence"),
) -> None:
    """Replay a persisted run."""
    config = AppConfig.from_env()
    storage = SQLiteStorage(config.db_path)
    storage.initialize()

    try:
        payload = storage.load_run(run_id)
    except StorageError as exc:
        console.print(f"[red]replay failed:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    run = payload["run"]
    console.print(
        f"Run {run['run_id']} | trigger={run['trigger_type']} | status={run['status']} | at={run['timestamp']}"
    )

    report = payload.get("report")
    if report:
        console.print("\n" + report["generated_markdown"])
    else:
        console.print("\nNo report stored for this run.")

    if debug:
        alerts = payload["alerts"]
        if alerts:
            table = Table(title="Persisted Alerts")
            table.add_column("Symbol")
            table.add_column("Type")
            table.add_column("Severity")
            table.add_column("Observed", justify="right")
            table.add_column("Threshold", justify="right")
            for row in alerts:
                table.add_row(
                    row["symbol"],
                    row["signal_type"],
                    row["severity"],
                    f"{row['observed_value']:.3f}",
                    f"{row['threshold']:.3f}",
                )
            console.print(table)

            console.print("\nAlert metadata:")
            for row in alerts:
                meta = json.loads(row["metadata_json"])
                console.print(f"- {row['symbol']} {row['signal_type']}: {meta}")

        evidence = payload["evidence"]
        if evidence:
            table = Table(title="Persisted Evidence")
            table.add_column("Symbol")
            table.add_column("Score", justify="right")
            table.add_column("Source")
            table.add_column("Title")
            for row in evidence:
                table.add_row(
                    row["symbol"],
                    f"{row['relevance_score']:.3f}",
                    row["source"],
                    row["title"],
                )
            console.print(table)


def main() -> None:
    app()


if __name__ == "__main__":
    main()

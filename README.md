# AlphaInsight

AlphaInsight is a Python CLI for portfolio intelligence. It combines deterministic market analytics with evidence-grounded LLM reasoning to generate daily reports, anomaly scans, and explainable stock move analysis.

## Why AlphaInsight

- Deterministic signal engine for repeatable alerts (`ATR`, return z-score, volume spike)
- Portfolio-level analytics (weights, P&L, concentration, sector exposure)
- Evidence-first explanation workflow with ranked sources and citations
- Optional LLM narrative layer for report summarization
- Local SQLite persistence for run history, replay, and auditability

## Architecture at a Glance

### `report` pipeline
1. Load portfolio JSON and alert/profile settings.
2. Fetch market snapshots (Yahoo Finance).
3. Compute signals + portfolio analytics.
4. Optionally generate LLM narrative sections.
5. Render markdown report and persist run artifacts.

### `explain` pipeline
1. Classify event type for a target symbol.
2. Generate search queries.
3. Retrieve evidence (Tavily) and rank by relevance.
4. Generate LLM analysis grounded in top-ranked evidence.
5. Render markdown explanation with citations and persist evidence usage.

## Requirements

- Python `>=3.12`
- [uv](https://docs.astral.sh/uv/) (recommended)
- API keys for LLM/evidence features:
  - OpenAI (`OPENAI_API_KEY`)
  - Tavily (`TAVILY_API_KEY`, required for `explain`)

## Installation

```bash
# from repository root
uv sync --extra dev
```

This installs runtime and development dependencies and exposes the `alpha` CLI through `uv run`.

Optional editable install:

```bash
uv pip install -e .
```

## Configuration

AlphaInsight loads `.env` automatically at runtime (existing shell environment variables take precedence).

Create `.env` in the repository root:

```bash
OPENAI_API_KEY=your_openai_key
TAVILY_API_KEY=your_tavily_key
OPENAI_MODEL=gpt-5.3
OPENAI_REPORT_MODEL=gpt-5.3
ALPHA_DB_PATH=.alphainsight/alphainsight.db
ALPHA_TOP_EVIDENCE=5
```

### Environment variables

| Variable | Default | Used by | Notes |
| --- | --- | --- | --- |
| `OPENAI_API_KEY` | _none_ | `report` (LLM mode), `explain` | Required for LLM reasoning |
| `OPENAI_MODEL` | `gpt-5.3` | `explain` | General reasoning model |
| `OPENAI_REPORT_MODEL` | `OPENAI_MODEL` | `report` | Daily report narrative model |
| `TAVILY_API_KEY` | _none_ | `explain` | Required for evidence retrieval |
| `ALPHA_DB_PATH` | `.alphainsight/alphainsight.db` | all commands | SQLite file path |
| `ALPHA_TOP_EVIDENCE` | `5` | reasoning flow | Global evidence cap |

## Quick Start

Use the included sample portfolio:

```bash
uv run alpha report --portfolio portfolio.sample.json
```

Run deterministic-only report (no OpenAI key required):

```bash
uv run alpha report --portfolio portfolio.sample.json --no-llm-summary
```

Scan for anomalies:

```bash
uv run alpha scan --portfolio portfolio.sample.json --min-severity medium
```

Explain a move for a symbol:

```bash
uv run alpha explain NVDA --portfolio portfolio.sample.json --top-k 5
```

Replay a historical run:

```bash
uv run alpha replay 1 --debug
```

## Example Output

Sample daily report preview:

![AlphaInsight daily report example](assets/daily_report.jpg)

## CLI Reference

### `alpha report`
Generate a daily portfolio report.

Common options:
- `--portfolio PATH` (required)
- `--as-of YYYY-MM-DD`
- `--llm-summary / --no-llm-summary`
- `--output PATH`
- `--debug`

Behavior:
- Defaults to `--llm-summary`.
- Fails fast if `OPENAI_API_KEY` is missing and LLM summary is enabled.

### `alpha scan`
Detect anomaly signals across holdings.

Common options:
- `--portfolio PATH` (required)
- `--as-of YYYY-MM-DD`
- `--min-severity low|medium|high`
- `--output PATH`
- `--debug`

### `alpha explain SYMBOL`
Generate evidence-grounded explanation for a stock move.

Common options:
- `SYMBOL` (required argument)
- `--portfolio PATH` (required)
- `--as-of YYYY-MM-DD`
- `--top-k 1..10`
- `--output PATH`
- `--debug`

Behavior:
- Requires both `TAVILY_API_KEY` and `OPENAI_API_KEY`.

### `alpha replay RUN_ID`
Replay persisted output for a previous run.

Options:
- `RUN_ID` (required argument)
- `--debug` (includes persisted alerts/evidence tables)

## Portfolio File Format

Start from [`portfolio.sample.json`](portfolio.sample.json).

Top-level structure:

```json
{
  "schema_version": "1.0",
  "settings": {
    "currency": "USD",
    "alerts": {
      "atr_k": 2.0,
      "zscore_threshold": 2.5,
      "volume_spike": 1.5
    },
    "report_profile": {
      "tone": "balanced",
      "detail_level": "concise",
      "horizon": "swing",
      "focus_areas": ["risk", "drivers", "positioning"],
      "risk_preference": "moderate"
    }
  },
  "assets": [
    {
      "symbol": "NVDA",
      "shares": 100,
      "average_cost": 173.23,
      "sector": "Technology"
    }
  ]
}
```

Notes:
- `assets` must be non-empty and symbols must be unique.
- `average_cost` is preferred; legacy `entry_price` is still accepted.
- `shares` and cost fields must be positive numbers.

## Persistence and Replay

Runs are stored in SQLite (`ALPHA_DB_PATH`) with these tables:
- `runs`
- `alerts`
- `evidence`
- `reports`
- `evidence_usage`

Each successful command prints `Run ID` and `Report ID`, which can be replayed later via `alpha replay`.

## Development

Run test suite:

```bash
uv run pytest
```

Lint:

```bash
uv run ruff check .
```

Type check:

```bash
uv run mypy src
```

## Project Layout

```text
src/alphainsight/
  cli.py                # Typer CLI entrypoint
  graph/                # Report/explain orchestration
  market_data.py        # Price/volume snapshot retrieval
  signals.py            # ATR, z-score, and volume signal logic
  analytics.py          # Portfolio-level analytics
  evidence_fetcher.py   # Tavily retrieval
  evidence_ranker.py    # Evidence ranking
  reasoning.py          # OpenAI reasoning for explain
  report_reasoning.py   # OpenAI narrative for report
  reporting.py          # Markdown renderers
  storage.py            # SQLite persistence

tests/
  unit/
  integration/
```

## Limitations

- Market data quality and availability depend on upstream providers.
- LLM output is probabilistic and should be treated as decision support, not financial advice.
- The current interface is CLI-only (no web UI/API server).

## Contributing

1. Create a feature branch (`codex/<topic>` naming recommended).
2. Add or update tests for behavior changes.
3. Run `pytest`, `ruff`, and `mypy` before opening a PR.
4. Include a short description of user-facing changes.

## License

No license file is currently included in this repository. Add a `LICENSE` file before distributing outside private/internal use.

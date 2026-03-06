
# 📈 AlphaInsight 
## Trading Assistant Agent
### LangGraph-Based Portfolio Intelligence System

---

## 1. Project Overview

**AlphaInsight** is an AI-powered trading assistant that monitors a user's investment portfolio, detects unusual market movements, retrieves relevant financial news, and generates structured intelligence reports.

The system integrates portfolio awareness, market data analysis, financial news retrieval, and evidence‑based reasoning with LLMs to produce **portfolio intelligence summaries**, rather than simple price alerts.

The platform focuses on three primary capabilities:

1. Daily portfolio reports
2. Detection of unusual price movements
3. Evidence-based explanations of potential market drivers

The architecture follows a structured reasoning pipeline:

```
Perception → Signal Detection → Evidence Retrieval → Evidence Ranking → Reasoning → Reporting
```

This design improves reasoning transparency, reduces hallucination risk, and simplifies debugging and evaluation.

---

## 2. Design Principles

### 2.1 Portfolio-Centric Intelligence

All analysis begins from the **user’s portfolio**, ensuring insights remain relevant. The agent prioritizes large positions, unusually volatile assets, and holdings affected by significant market events.

### 2.2 Evidence-Based Reasoning

The system strictly separates data collection, evidence ranking, and LLM reasoning. The LLM is only allowed to reason using **ranked evidence**, which reduces hallucination and ensures explanations remain grounded in retrieved information.

### 2.3 Deterministic Data Layer

All numerical computations are performed using deterministic code, including price calculations, volatility indicators, anomaly detection, and evidence ranking. LLMs are only responsible for interpreting evidence and generating natural‑language reports.

### 2.4 Progressive System Complexity

The MVP focuses on daily portfolio monitoring, volatility detection, and news explanation. Future extensions may include intraday monitoring, multi-agent analysis, and trading strategy evaluation.

---

## 3. System Architecture

### High-Level Workflow

```
Load Portfolio
      ↓
Market Snapshot
      ↓
Signal Detection
      ↓
Event Classification
      ↓
Search Planning
      ↓
Evidence Retrieval
      ↓
Evidence Ranking
      ↓
LLM Reasoning
      ↓
Report Generation
      ↓
Persistence & Notification
```

The architecture ensures that LLMs operate on **structured inputs** rather than raw search results.

---

## 4. Core System Components

### 4.1 Portfolio Loader

Loads and validates portfolio configuration from a local JSON file. It parses portfolio holdings, normalizes symbols, computes position weights, and identifies priority assets.

Example schema:

```
{
  "schema_version": "1.0",
  "settings": {
    "currency": "USD",
    "alerts": {
      "atr_k": 2.0,
      "zscore_threshold": 2.5,
      "volume_spike": 1.5
    }
  },
  "assets": [
    {
      "symbol": "TSLA",
      "shares": 10,
      "sector": "Consumer Cyclical",
      "note": "Long-term growth thesis",
      "priority": "core"
    }
  ]
}
```

Assets may optionally include `priority`, `entry_price`, and `tags`.

---

### 4.2 Market Data Engine

Retrieves market data for portfolio assets using:

```
yfinance
```

Collected data includes the latest price, daily return, daily high/low, trading volume, and historical OHLC data. These values are used for volatility modeling, anomaly detection, and portfolio return estimation.

---

### 4.3 Signal Detection Layer

The system detects abnormal price movements using multiple indicators to reduce false positives.

#### ATR-Based Volatility Detection

Average True Range (ATR) measures typical price volatility.

```
ATR_14 = average(TrueRange) over past 14 days
```

Alert condition:

```
|daily_move| > ATR_k × ATR_14
```

Default:

```
ATR_k = 2
```

#### Return Z-Score Detection

Statistically unusual returns are detected using:

```
Z = (today_return - mean_return) / std_return
```

Alert condition:

```
|Z| > threshold
```

Default:

```
Z > 2.5
```

#### Volume Spike Confirmation

Price movements accompanied by elevated volume are more likely event-driven.

```
today_volume / avg_volume_20d > volume_spike
```

Default:

```
volume_spike = 1.5
```

Volume confirmation increases anomaly confidence.

---

### 4.4 Event Classification

The system categorizes price movements into contextual types:

```
MARKET_WIDE
SECTOR_MOVE
SINGLE_STOCK
UNKNOWN
```

Classification uses index performance, sector ETF movement, and peer stock behavior to guide the search strategy.

---

### 4.5 Search Planning

Instead of issuing a single generic query, the system generates multiple targeted queries.

Example for NVDA:

```
NVDA earnings news
Nvidia analyst upgrade downgrade
Nvidia semiconductor industry news
Nvidia regulatory investigation
Nvidia guidance update
```

Multiple queries improve **news recall**.

---

### 4.6 Evidence Retrieval

News articles are retrieved using a search API such as:

```
Tavily Search
```

Each article is stored with metadata including title, source, publish time, summary, and URL. Results are stored before ranking.

---

### 4.7 Evidence Ranking

Retrieved articles are ranked using deterministic scoring based on recency, source credibility, query relevance, event keywords (e.g., earnings or guidance), and deduplication.

Top **3–5 articles** are selected for reasoning.

---

### 4.8 LLM Reasoning Engine

The LLM analyzes ranked evidence to infer potential drivers of price movement.

Recommended model:

```
Gemini 1.5 Pro
```

Output structure:

```
Observed movement
High-confidence drivers
Possible drivers
Supporting evidence
Risk factors
Upcoming events to watch
```

This structure reduces overconfident explanations.

---

### 4.9 Portfolio-Level Analytics

Beyond individual stock analysis, the system evaluates portfolio-level performance. Metrics include estimated daily portfolio return, top contributors to gains, top detractors, and sector exposure overview.

This provides **portfolio context for the daily report**.

---

### 4.10 Report Generator

Reports are generated in structured Markdown format.

Example:

```
# Portfolio Intelligence Report

## Market Overview

Summary of macro market conditions.

## Portfolio Performance

Estimated daily portfolio return.

Top contributors:
- NVDA
- TSLA

Top detractors:
- AAPL

## Stock-Level Insights

### NVDA
Price movement summary
Likely drivers
Supporting evidence
Risk factors

### TSLA
...

## Key Risks to Watch

Upcoming events or macro risks.

## Disclaimer

Informational purposes only.
```

---

### 4.11 Persistence Layer

The system logs activity in **SQLite**.

Tables include:

**runs**
```
run_id
timestamp
trigger_type
```

**alerts**
```
symbol
signal_type
threshold
observed_value
```

**evidence**
```
symbol
title
source
publish_time
relevance_score
url
```

**evidence_usage**
```
report_id
evidence_id
```

**reports**
```
run_id
generated_markdown
```

This logging enables debugging, replay capability, and evaluation of reasoning quality.

---

## 5. LangGraph Agent Workflow

### Agent State Structure

Example state object:

```
portfolio
market_data
signals
alerts
search_queries
retrieved_evidence
ranked_evidence
analysis
report
```

### Graph Nodes

| Node | Responsibility |
|-----|----------------|
| LoadPortfolio | Parse portfolio |
| MarketSnapshot | Retrieve market data |
| SignalDetection | ATR/Z-score/volume alerts |
| EventClassifier | Identify event type |
| SearchPlanner | Generate search queries |
| EvidenceFetch | Retrieve news |
| EvidenceRanker | Score and filter evidence |
| ReasoningEngine | LLM analysis |
| PortfolioAnalytics | Compute portfolio metrics |
| ReportWriter | Generate report |
| PersistResults | Store outputs |

---

## 6. CLI Interface

The CLI is implemented using:

```
rich
```

Example commands:

Generate daily report

```
alpha report
```

Scan for anomalies

```
alpha scan
```

Explain specific stock movement

```
alpha explain NVDA
```

Replay previous run

```
alpha replay RUN_ID
```

### Debug Mode

Debug mode reveals internal reasoning steps.

```
alpha explain NVDA --debug
```

Displayed information includes triggered signals, ATR/Z-score values, search queries, retrieved evidence, and ranked evidence.

---

## 7. Technology Stack

| Layer | Technology |
|------|-------------|
| Agent Framework | LangGraph |
| LLM | ChatGPT 5.3 |
| Market Data | yfinance |
| Search API | Tavily |
| CLI | Rich |
| Storage | SQLite |
| Data Processing | Pandas |

---

## 8. Development Roadmap

### Phase 1 — Core Framework

Build the portfolio loader, LangGraph pipeline, market data retrieval, and simple report generation.

Deliverable:

```
alpha report
```

### Phase 2 — Signal Detection

Implement ATR volatility detection, return Z-score detection, and volume spike detection.

Deliverable:

```
alpha scan
```

### Phase 3 — Evidence Pipeline

Implement search planning, evidence retrieval, and deterministic ranking to support movement explanations.

### Phase 4 — Portfolio Intelligence

Add portfolio performance analysis, contributor/detractor identification, and structured reporting.

Deliverable: daily portfolio intelligence report.

### Phase 5 — Reliability Improvements

Add SQLite persistence, replay capability, debugging tools, and error handling to stabilize the assistant workflow.

---

## 9. Future Extensions

Potential upgrades include intraday monitoring with minute-level anomaly detection, multi-agent analysis (technical, macro, and sentiment specialists), push notification systems via email or messaging platforms, and strategy backtesting for signals generated by the system.

---

## 10. Expected Outcomes

Upon completion, AlphaInsight will provide automated portfolio monitoring, anomaly detection for holdings, evidence-based explanations of price movements, and structured market intelligence reports.

The system serves both as a **personal trading assistant** and as a **research platform for AI-driven financial agents**.

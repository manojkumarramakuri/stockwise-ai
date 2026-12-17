# StockWise AI

<p align="left">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white">
  <img alt="Streamlit" src="https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Data%20APIs-009688?logo=fastapi&logoColor=white">
  <img alt="Machine learning" src="https://img.shields.io/badge/ML-Scikit--learn-F7931E?logo=scikitlearn&logoColor=white">
  <a href="https://github.com/manojkumarramakuri/stockwise-ai/actions/workflows/python-checks.yml"><img alt="Python checks" src="https://github.com/manojkumarramakuri/stockwise-ai/actions/workflows/python-checks.yml/badge.svg"></a>
</p>

**Indian equity analytics and experimental machine learning, built as an end-to-end computer science project by Manoj Kumar Ramakuri.**

StockWise AI brings NSE and BSE market exploration, technical charts, transparent market-data availability, factor-based summaries and experimental predictive analytics together in a Python application. The goal is to study how data engineering, model evaluation and usable software interfaces come together in a real-world financial-data problem.

## What this repository contains

- Interactive Streamlit dashboard with Indian stock search, stock and index details, technical charts and market overviews.
- NIFTY 50, SENSEX and BANK NIFTY views with selectable historical ranges and latest-available provider timestamps.
- A five-factor CRISP summary covering Momentum, Value, Quality, Stability and Sentiment. Missing reliable inputs remain unavailable rather than being invented.
- Market-data explorer for mutual funds, derivatives and IPO source captures, backed by SQLite.
- Optional FastAPI market-data router and provider adapters, with freshness and data-quality checks.
- Experimental model estimates. These are research outputs, not guaranteed forecasts or trading instructions.

## Architecture

```mermaid
flowchart LR
    A[Market data providers] --> B[Fetch, validate and cache]
    B --> C[Historical price analysis]
    B --> D[(SQLite market database)]
    C --> E[Technical indicators and experimental ML]
    D --> F[Market-data API router]
    C --> G[Streamlit dashboard]
    E --> G
    D --> G
    F -. Optional API integration .-> G
```

## Explore the code

| Component | Location | Responsibility |
| --- | --- | --- |
| Dashboard | [app.py](app.py) | Stock search, market overview and interactive analytics |
| Index intelligence | [index_intelligence.py](index_intelligence.py) | Index detail charts and market context |
| Factor summaries | [stockwise_crisp_summary.py](stockwise_crisp_summary.py) | Five-factor scores and explicit missing-data handling |
| Quote service | [live_market.py](live_market.py) | Latest-available quotes, symbol validation, caching and timestamps |
| NSE adapter | [nse_market_adapter.py](nse_market_adapter.py) | Optional official MCP quote integration |
| Market explorer | [pages/2_Market_Data.py](pages/2_Market_Data.py) | Mutual funds, F&O, IPO captures and feed health |
| Data ingestion | [market_data/refresh_feeds.py](market_data/refresh_feeds.py) | Fetch and normalize external feeds |
| API router | [market_data/normalized_api.py](market_data/normalized_api.py) | Query normalized SQLite market data |
| CI | [.github/workflows/python-checks.yml](.github/workflows/python-checks.yml) | Python syntax and requirements checks |

## Quick start

Use Python 3.11 in a virtual environment. From the repository root:

```bash
git clone https://github.com/manojkumarramakuri/stockwise-ai.git
cd stockwise-ai
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the Streamlit URL shown in your terminal (typically `http://localhost:8501`). The stock dashboard depends on external data availability. The optional NSE MCP integration may require the separately installed `mcp` package and access to its provider.

To populate the normalized market database:

```bash
python market_data/refresh_feeds.py
```

The Market Data page can also request a refresh from the dashboard. Read the [market-data guide](market_data/README.md) for source details, environment configuration and coverage limitations.

## Machine learning research

During local project development, the advanced directional-classification experiment used 914,880 historical rows across 1,984 stocks and a 47-column feature dataset. Features included returns, RSI, MACD, momentum and volume measures. Logistic Regression, Random Forest and XGBoost were compared against a majority-class baseline using time-ordered evaluation.

| Model | Reported held-out accuracy | Reported balanced accuracy |
| --- | ---: | ---: |
| Majority baseline | 52.28% | 50.00% |
| Logistic Regression | 52.42% | 51.89% |
| Random Forest | 54.86% | 53.65% |
| XGBoost | 54.78% | 53.78% |

These are **reported historical local experiment results**, not a live performance claim. The complete evaluation artifacts and training pipeline from the later local experiments are not yet verified as included in this public repository snapshot. Directional accuracy above a baseline is not evidence of reliable trading profitability. Future work includes publishing appropriate reproducible evaluation scripts, calibration results and transaction-cost-aware walk-forward tests.

## Local checks

The unit tests use small synthetic inputs, avoid live network requests and cover symbol validation, momentum, stability and missing factor scores. After installing the requirements, run:

```bash
python -m unittest discover -s tests -v
```

The repository includes separate [syntax checks](.github/workflows/python-checks.yml) and [analytics unit tests](.github/workflows/unit-tests.yml). Consult the Actions tab for the actual result of each workflow.

## Engineering principles

- Prefer transparent source labels and freshness information to simulated prices.
- Never treat missing market-data coverage as a successful ingestion.
- Separate the dashboard, data providers and normalized API logic.
- Use time-aware evaluation for market predictions and compare to simple baselines.
- Keep credentials, generated data, model artifacts and private configuration out of source control.

## Roadmap

- [ ] Synchronize the latest local training and application changes after reviewing them for secrets and data permissions.
- [ ] Add reproducible evaluation scripts and a small synthetic test dataset.
- [x] Add initial deterministic unit tests for symbol validation and factor analytics.
- [ ] Expand offline and integration test coverage.
- [ ] Add verified application screenshots and a short demo.

## Data and limitations

Quotes from Yahoo Finance are best-effort and can be delayed. Exchange feeds can be unavailable or restricted; IPO source-table captures are not automatically verified live issue listings, and derivatives bhavcopy data is not a live options feed. This is an academic and software-engineering project for market analytics, not financial advice.

---

**Author:** Manoj Kumar Ramakuri · [GitHub profile](https://github.com/manojkumarramakuri)

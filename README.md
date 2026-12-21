# Portfolio Simulator

A research-only, reproducible portfolio simulation engine for a **$10,000,000 USD** multi-asset ETF portfolio.

## Initial universe

| Ticker | Exposure |
|---|---|
| SPY | US large-cap equities |
| IWM | US small-cap equities |
| EFA | Developed-market equities |
| EEM | Emerging-market equities |
| VNQ | US real estate |
| AGG | US investment-grade bonds |
| IEF | Intermediate US Treasuries |
| TIP | US inflation-protected bonds |
| GLD | Gold |
| DBC | Broad commodities |

## MVP capabilities

- Yahoo Finance daily history ingestion, including OHLCV, adjusted close, dividends and splits.
- Coverage and data-quality audit with CSV report.
- Buy-and-hold and equal-weight portfolios.
- Twice-monthly scheduled rebalancing.
- Proportional transaction costs and portfolio accounting.
- CAGR, volatility, Sharpe ratio, maximum drawdown and turnover metrics.
- Configurable, deterministic runs and automated tests.

## Quick start

Python 3.10+:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -e ".[dev]"
portfolio-sim download
portfolio-sim audit
portfolio-sim backtest --strategy equal_weight
pytest
```

Edit `config/default.yaml` to change capital, tickers, data range, rebalance dates and transaction costs.

## Data and research caveats

Yahoo Finance access through `yfinance` is unofficial and subject to provider terms. This project is for research and education. It does not place trades or connect to a brokerage.

ETF histories begin at each fund's actual inception. The engine does not silently substitute index proxies or fabricate pre-inception returns. Adjusted close is a vendor-provided adjustment series and should be validated before relying on it for total-return accounting.

The initial simulator uses daily close-based portfolio valuation and a simple proportional transaction-cost model. It does not yet model bid-ask spreads, market impact, intraday execution, NAV premiums/discounts, taxes, historical holdings or point-in-time index membership. Rebalance signals are formed using data available through the prior session and applied at the next session close to avoid same-close look-ahead.

Backtest results are research hypotheses, not investment recommendations. Robustness, walk-forward testing and realistic execution modelling are required before drawing conclusions.

## Project structure

```
src/portfolio_sim/
  cli.py
  config.py
  data/yahoo.py
  data/validation.py
  portfolio/accounting.py
  portfolio/rebalance.py
  strategies/equal_weight.py
  backtest/engine.py
  backtest/metrics.py
tests/
config/default.yaml
```

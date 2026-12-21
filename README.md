# Portfolio Simulator

A research-only, reproducible portfolio simulation engine for a **$10,000,000 USD** multi-asset ETF portfolio.

## Project status

The engineering foundation is complete. Phase 1 market-data infrastructure is in progress. The provider interface, Yahoo adapter, normalized daily observations, corporate-action event mapping, and deterministic validation are being implemented and reviewed.

No full historical coverage audit has yet been run for the ten ETFs. Existing backtest output is provisional and must not be used to draw investment conclusions until the data and accounting milestones are complete.

See:
- [System architecture](docs/architecture/system-overview.md)
- [Market-data flow](docs/architecture/data-flow.md)
- [Canonical market-data contract](docs/architecture/market-data-contract.md)
- [Accounting specification](docs/architecture/accounting-model.md)
- [Execution specification](docs/architecture/execution-model.md)
- [Phase 0 acceptance criteria](docs/phases/phase-0-acceptance.md)
- [Phase 1 acceptance criteria](docs/phases/phase-1-acceptance.md)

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

## MVP capabilities under development

- Yahoo Finance daily history ingestion, including OHLCV, adjusted close, dividends and splits.
- Provider-independent market-data contract and retrieval provenance.
- Coverage and data-quality audit.
- Buy-and-hold and equal-weight portfolios.
- Twice-monthly scheduled rebalancing.
- Portfolio accounting and configurable transaction costs.
- Performance and risk analytics.
- Reproducible configuration and automated tests.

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

ETF histories begin at each fund's actual inception. The engine does not silently substitute index proxies or fabricate pre-inception returns. Adjusted close is a vendor-provided adjustment series and is not an executable historical price.

The current accounting implementation is a scaffold. It does not yet provide complete distribution and split accounting, next-session execution, realistic spreads or market impact. Backtest results must not be interpreted as validated investment performance.

## Development principles

- Preserve raw downloaded files separately from normalized research inputs.
- Never forward-fill prices across missing observations without an explicit policy.
- Record configuration and data retrieval timestamps.
- Use point-in-time instrument availability; do not fabricate pre-inception ETF returns.
- Treat backtest results as hypotheses requiring walk-forward and robustness testing.
- Keep accounting independent of strategy and optimizer implementations.

## Development workflow

Work on a phase-specific branch, add tests and documentation, and open a pull request into `main`. Do not merge a phase until its acceptance criteria and CI checks pass.

# Portfolio Simulator

A research-only, reproducible portfolio simulation engine for a **$10,000,000 USD** multi-asset ETF portfolio.

## Python compatibility

Python 3.12 is the project's baseline and the only required CI runtime. Python
3.13 is also within the declared supported version range, but it is not a
separate required CI gate. Dependency compatibility should be checked when
upgrading the environment.

## Project status

The engineering foundation and the first market-data implementation slice are merged. Phase 1 is continuing with exchange-calendar-aware coverage validation, normalized Parquet persistence, and the historical Yahoo coverage audit.

No full historical coverage audit has yet been run for the ten ETFs. Existing backtest output is provisional and must not be used to draw investment conclusions until the data and accounting milestones are complete.

See:
- [System architecture](docs/architecture/system-overview.md)
- [Market-data flow](docs/architecture/data-flow.md)
- [Canonical market-data contract](docs/architecture/market-data-contract.md)
- [Accounting specification](docs/architecture/accounting-model.md)
- [Execution specification](docs/architecture/execution-model.md)
- [Phase 0 acceptance criteria](docs/phases/phase-0-acceptance.md)
- [Phase 1 acceptance criteria](docs/phases/phase-1-acceptance.md)
- [ADR-006: calendar and Parquet storage](docs/decisions/ADR-006-calendar-and-parquet-storage.md)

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
- Exchange-calendar-aware coverage and data-quality audit.
- Immutable normalized Parquet snapshots.
- Buy-and-hold and equal-weight portfolios.
- Twice-monthly scheduled rebalancing.
- Portfolio accounting and configurable transaction costs.
- Performance and risk analytics.
- Reproducible configuration and automated tests.

## Quick start

Python 3.12+:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -e ".[dev]"
portfolio-sim download
portfolio-sim audit
portfolio-sim backtest --strategy equal_weight
pytest
```

Edit `config/default.yaml` to change capital, tickers, data range, storage paths, calendar, rebalance dates and transaction costs.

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

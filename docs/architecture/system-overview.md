# System overview

## Purpose

The Portfolio Simulator is a research-only engine for historical portfolio experiments. It does not submit orders to brokers, provide investment advice, or claim executable live-trading performance.

The initial portfolio is USD 10,000,000 and the initial research universe is the ten US-listed ETFs in `config/default.yaml`.

## Architectural boundaries

The system is a modular monolith. Modules communicate through explicit Python interfaces and typed tabular/domain objects. We will not introduce services, message brokers, orchestration clusters or a production database until measured requirements justify them.

| Component | Responsibility |
|---|---|
| Data providers | Retrieve vendor observations and corporate actions |
| Raw data store | Preserve source responses without silent modification |
| Data validation | Check schema, chronology, coverage and economic consistency |
| Normalized data | Provide documented, consistent research inputs |
| Research features | Calculate signals using only information available at each timestamp |
| Allocation models | Convert permitted information into target weights |
| Portfolio simulator | Apply orders, cash flows, corporate actions and valuation |
| Risk and analytics | Calculate portfolio exposures and performance |
| Experiment registry | Record data, configuration, code and result provenance |

## Dependency direction

Strategies and optimizers may depend on documented market-data and portfolio interfaces. The accounting engine must not depend on any particular strategy. Data ingestion must not import strategy or backtesting modules.

## Reproducibility

Every experiment must identify:
- source and retrieval timestamp for each dataset;
- normalized dataset fingerprint;
- configuration and strategy version;
- valuation and execution conventions;
- evaluation period and benchmark definitions;
- software revision.

Raw market data and credentials must not be committed to Git. Dataset artifacts are stored locally during the initial MVP.

## Non-goals for the MVP

Live trading, broker connectivity, intraday execution, multi-user services, distributed computation and production deployment are explicitly out of scope.

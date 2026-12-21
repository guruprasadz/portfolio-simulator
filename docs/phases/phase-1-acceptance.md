# Phase 1: Market data infrastructure

## Objective

Create a reproducible, provider-independent market-data pipeline for the initial US-listed ETF universe. The pipeline must preserve source observations, normalize them without changing their meaning, and produce an auditable coverage and quality report.

Phase 1 does not implement portfolio accounting, return forecasting, or strategy evaluation. It does not certify Yahoo Finance as complete or suitable for production use.

## Initial instrument universe

| Ticker | Intended exposure |
|---|---|
| SPY | US large-cap equities |
| IWM | US small-cap equities |
| EFA | Developed international equities |
| EEM | Emerging-market equities |
| VNQ | US real estate |
| AGG | US investment-grade bonds |
| IEF | Intermediate US Treasuries |
| TIP | US inflation-protected bonds |
| GLD | Gold |
| DBC | Broad commodities |

The portfolio base currency is USD. The instruments are US-listed ETFs. Their underlying economic exposures and currency risks are not necessarily limited to the United States or USD.

## Deliverables

- [x] Provider-independent interface for daily history retrieval.
- [x] Yahoo Finance adapter isolated behind that interface.
- [x] Canonical records for daily bars, distributions, splits, and retrieval snapshots.
- [x] Timezone-aware conversion to exchange session dates, with duplicate normalized sessions rejected.
- [x] Raw provider responses retained separately from normalized datasets, with SHA-256 provenance.
- [x] Deterministic validation for schema, duplicate sessions, ordering, OHLC relationships, price/volume validity, and corporate-action fields.
- [x] Explicit exchange-calendar utility for US-listed ETF session coverage.
- [x] Normalized bars, distributions, and splits persisted separately in Parquet.
- [x] Historical coverage audit executed and reviewed for all ten ETFs.
- [x] Validation compares observed data against an explicitly selected exchange calendar.
- [x] Coverage is evaluated only within each ticker's observed first-to-last session range.
- [x] Field-level missing-value counts include adjusted close and volume.
- [x] Tests use synthetic fixtures and do not require network access.
- [x] No blanket forward-fill, interpolation, or synthetic pre-inception ETF history.
- [x] No credentials, raw downloads, or generated reports committed to Git.
- [x] Documentation records measured Yahoo coverage findings and limitations.

## Coverage audit findings

The local Yahoo Finance audit was generated on 2026-12-21. The report covered observations through 2026-12-18 for all ten tickers.

| Ticker | Observations | First observed session | Last observed session | Missing expected sessions |
|---|---:|---|---|---:|
| SPY | 5,274 | 2006-01-03 | 2026-12-18 | 0 |
| IWM | 5,274 | 2006-01-03 | 2026-12-18 | 0 |
| EFA | 5,274 | 2006-01-03 | 2026-12-18 | 0 |
| EEM | 5,274 | 2006-01-03 | 2026-12-18 | 0 |
| VNQ | 5,274 | 2006-01-03 | 2026-12-18 | 0 |
| AGG | 5,274 | 2006-01-03 | 2026-12-18 | 0 |
| IEF | 5,274 | 2006-01-03 | 2026-12-18 | 0 |
| TIP | 5,274 | 2006-01-03 | 2026-12-18 | 0 |
| GLD | 5,274 | 2006-01-03 | 2026-12-18 | 0 |
| DBC | 5,251 | 2006-02-06 | 2026-12-18 | 0 |

The audit reported zero duplicate dates, unsorted observations, missing required values, missing adjusted-close values, missing volume values, invalid OHLC rows, non-positive prices, non-finite prices, and negative-volume rows for every ticker.

The audit reported the following corporate-action event counts:

| Ticker | Distribution events | Split events |
|---|---:|---:|
| SPY | 84 | 0 |
| IWM | 84 | 0 |
| EFA | 41 | 0 |
| EEM | 44 | 1 |
| VNQ | 83 | 0 |
| AGG | 252 | 0 |
| IEF | 252 | 0 |
| TIP | 183 | 0 |
| GLD | 0 | 0 |
| DBC | 9 | 0 |

These results establish structural and calendar coverage within each observed history. They do not prove price accuracy, completeness of corporate-action amounts, or point-in-time correctness. Corporate-action reconciliation and independent price validation remain research-quality follow-up work.

## Initial common research window

The audit shows that DBC is the latest-starting instrument in the initial universe, with its first observed session on 2006-02-06. To avoid relying on the partial 2006 launch year and to provide a clean, conservative common window, the project default research start is **2007-01-01**.

This is a research-window choice, not a claim that all ETFs were launched in 2007. The configured start date must be applied consistently to downloads, validation, and backtests. No pre-inception proxy substitution is permitted.

After changing the configured start date, rerun the download and audit locally so the persisted dataset and coverage report correspond to the new research window. The historical audit table above remains a record of the original 2006-start coverage run.

## Coverage audit requirements

The audit must record, per ticker:

- first and last observed session;
- number of observations;
- duplicate and out-of-order sessions;
- missing required fields and null counts by field;
- missing adjusted-close and volume values;
- invalid OHLC relationships and non-positive prices;
- negative volume;
- dividend and split event counts;
- gaps against the configured XNYS US equity-market session calendar;
- the instrument's actual observed history start, without assuming all ETFs existed at the configured start date.

A gap in the daily index is not automatically a data defect. Weekends, exchange holidays, pre-inception dates, suspensions, and provider omissions must not be conflated. The report evaluates only sessions between the first and last observed dates. A missing expected session is a coverage gap, but its cause remains unclassified until investigated.

The initial XNYS calendar is a shared US equity-market session reference. It is not a claim that every ETF has NYSE as its primary listing venue. Revisit the calendar if the universe expands to instruments with different sessions.

## Reproducible audit procedure

1. Install the project and development dependencies.
2. Run `portfolio-sim download` to retrieve all configured tickers.
3. Run `portfolio-sim audit` to generate `reports/yahoo_coverage_report.csv`.
4. Preserve the generated report with the retrieval snapshot identifiers and review each reported gap before drawing conclusions.

Network retrieval is intentionally excluded from CI. CI uses deterministic synthetic fixtures.

## Exit gate

Phase 1 is complete when the provider adapter, canonical data contracts, validation suite, normalized Parquet persistence, and reproducible coverage audit are implemented and reviewed. CI must pass on the supported Python versions. The actual ten-ETF audit has been executed and reviewed. Yahoo Finance is retained provisionally; no measured coverage gap currently justifies EODHD integration.

## Explicit non-goals

- No EODHD integration unless a measured gap justifies it and the user approves it.
- No proxy-index substitution before ETF inception.
- No return calculations based on adjusted close being treated as executable prices.
- No portfolio accounting or strategy-performance claims.

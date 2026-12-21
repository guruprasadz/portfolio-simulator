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

- [ ] Provider-independent interface for daily history retrieval.
- [ ] Yahoo Finance adapter isolated behind that interface.
- [ ] Explicit canonical schemas for daily bars, distributions, splits, and retrieval snapshots.
- [ ] Timezone-aware conversion to exchange session dates, with ambiguous or invalid timestamps rejected.
- [ ] Raw provider responses retained separately from normalized datasets.
- [ ] Deterministic validation for schema, duplicate sessions, ordering, OHLC relationships, price/volume validity, and corporate-action fields.
- [ ] Historical coverage audit for all ten ETFs.
- [ ] Coverage report distinguishes pre-inception dates, expected exchange sessions, non-session dates, and unexplained missing observations.
- [ ] Tests use synthetic fixtures and do not require network access.
- [ ] No blanket forward-fill, interpolation, or synthetic pre-inception ETF history.
- [ ] No credentials, raw downloads, or generated reports committed to Git.
- [ ] Documentation records provider limitations and any measured Yahoo coverage gaps.

## Coverage audit requirements

The audit must record, per ticker:

- first and last observed session;
- number of observations;
- duplicate and out-of-order sessions;
- missing required fields and null counts;
- invalid OHLC relationships and non-positive prices;
- negative or missing volume where volume is expected;
- dividend and split event counts;
- gaps against the appropriate US exchange-session calendar;
- the instrument's actual observed history start, without assuming all ETFs existed at the configured start date.

A gap in the daily index is not automatically a data defect. Weekends, exchange holidays, pre-inception dates, suspensions, and provider omissions must not be conflated. The report must label what can be established and leave uncertain causes explicitly unresolved.

## Exit gate

Phase 1 is complete only when the provider adapter, canonical data contracts, validation suite, and reproducible coverage audit are implemented and reviewed. CI must pass on the supported Python versions. Any Yahoo gaps must be presented with ticker, date range, affected fields, and evidence before an alternate data provider is proposed.

## Explicit non-goals

- No EODHD integration unless a measured gap justifies it and the user approves it.
- No proxy-index substitution before ETF inception.
- No return calculations based on adjusted close being treated as executable prices.
- No portfolio accounting or strategy-performance claims.

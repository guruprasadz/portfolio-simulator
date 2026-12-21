# Market-data flow

## Stages

1. **Retrieve:** call a provider adapter with explicit symbols, interval and date bounds.
2. **Preserve:** save the provider response as a timestamped raw snapshot and record retrieval metadata and a SHA-256 hash.
3. **Validate:** check required fields, index uniqueness, ordering, OHLC relationships, positive prices, non-negative volume and corporate-action fields.
4. **Normalize:** map provider-specific names and timestamp conventions to the project's canonical schema without inventing observations.
5. **Approve:** record validation outcomes and make only approved snapshots available to research runs.

## Current Yahoo adapter behavior

`YahooFinanceProvider` implements the provider-independent `MarketDataProvider` protocol. It retrieves each ticker separately and creates normalized daily bars, distributions, and split events.

- Immutable source-response CSV snapshots and snapshot metadata are written below `data/raw/snapshots/`.
- The snapshot metadata records request parameters, retrieval time, adapter version, and SHA-256 hashes.
- A latest-per-ticker CSV is also written in `data/raw/` for compatibility with the original CLI. It is a convenience export, not the immutable provenance record.
- Normalized records are currently returned in memory. Durable Parquet persistence is a later Phase 1 task.

Yahoo's daily timestamps are interpreted as local session labels. Timezone-aware values retain their exchange-local calendar date when converted to the canonical session date. Naive values are treated as already being session labels under the Yahoo daily-history convention.

## Canonical daily observation

The initial canonical record is keyed by instrument identifier and exchange session date. It keeps, where available, open, high, low, close, adjusted close, volume, distributions, split factor, currency, exchange, provider, retrieval timestamp and source snapshot identifier.

Market prices and adjusted/total-return series must be stored as distinct concepts. An adjusted close is not an executable price.

## Missing observations

A missing row is not automatically a zero return. It can mean a non-trading day, a pre-inception date, a provider omission, a halt or a failed download. The pipeline must classify or flag the reason. No blanket forward-fill or interpolation is permitted in the research dataset.

The current validation function can compare observations with an explicitly supplied expected-session index. It does not yet select or maintain an exchange calendar. Calendar-backed classification is still outstanding.

## Multi-asset calendar

The portfolio valuation calendar and each instrument's trading calendar are distinct. A portfolio-level date must not manufacture a tradable price for an instrument. Valuation policy for holidays and stale marks will be specified before multi-market assets are added.

## Provider decision

Yahoo Finance via yfinance is the initial prototype provider. It is an unofficial interface and is not assumed to be complete or licensed for commercial use. EODHD or another source is considered only after a documented coverage or quality gap is measured.

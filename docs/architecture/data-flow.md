# Market-data flow

## Stages

1. **Retrieve:** call a provider adapter with explicit symbols, interval and date bounds.
2. **Preserve:** save the provider response and retrieval metadata as a raw snapshot.
3. **Validate:** check required fields, index uniqueness, ordering, OHLC relationships, positive prices, non-negative volume and corporate-action fields.
4. **Normalize:** map provider-specific names and timestamp conventions to the project's canonical schema without inventing observations.
5. **Approve:** record validation outcomes and make only approved snapshots available to research runs.

## Canonical daily observation

The initial canonical record is keyed by instrument identifier and exchange session date. It keeps, where available, open, high, low, close, volume, distributions, split factor, currency, provider, retrieval timestamp and source snapshot identifier.

Market prices and adjusted/total-return series must be stored as distinct concepts. An adjusted close is not an executable price.

## Missing observations

A missing row is not automatically a zero return. It can mean a non-trading day, a pre-inception date, a provider omission, a halt or a failed download. The pipeline must classify or flag the reason. No blanket forward-fill or interpolation is permitted in the research dataset.

## Multi-asset calendar

The portfolio valuation calendar and each instrument's trading calendar are distinct. A portfolio-level date must not manufacture a tradable price for an instrument. Valuation policy for holidays and stale marks will be specified before multi-market assets are added.

## Provider decision

Yahoo Finance via yfinance is the initial prototype provider. It is an unofficial interface and is not assumed to be complete or licensed for commercial use. EODHD or another source is considered only after a documented coverage or quality gap is measured.

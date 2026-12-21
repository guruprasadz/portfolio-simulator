# ADR-005: Canonical market-data contract

- Status: Proposed for Phase 1 implementation
- Date: 2026-12-21

## Context

The initial downloader currently returns provider-shaped pandas DataFrames and writes CSV files directly. Research code must not depend on Yahoo-specific column names, timestamp behavior, or adjustment conventions. We also need to preserve the original source response so that normalization can be audited and repeated.

## Decision

Separate market data into four logical records.

### 1. Daily bar

One record per instrument and exchange session date:

- instrument identifier and ticker;
- exchange session date;
- open, high, low, close;
- adjusted close, when supplied by the provider, stored as a separate field;
- volume, when supplied;
- price currency;
- exchange/calendar identifier;
- provider identifier;
- source snapshot identifier.

Raw OHLC values remain unadjusted provider observations unless the provider explicitly documents otherwise. Adjusted close is not an executable price and must never overwrite close.

### 2. Distribution event

One record per instrument and ex-date, containing the cash distribution amount, currency, provider, source snapshot identifier, and any provider-supplied event metadata. The event amount must not be inferred from adjusted-close differences.

### 3. Split event

One record per instrument and effective date, containing the provider-supplied split ratio/factor and source snapshot identifier. Split semantics must be documented at the adapter boundary and normalized to one unambiguous convention before accounting consumes the event.

### 4. Retrieval snapshot

One record per retrieval operation, containing provider, requested tickers, requested date bounds, interval, retrieval timestamp (UTC), adapter/library version, source response hash, and retrieval status. Snapshot metadata makes it possible to identify exactly which source response produced a normalized dataset.

## Date and timezone convention

The canonical daily key is an exchange session date, not an arbitrary UTC timestamp. Provider timestamps must be interpreted using their supplied timezone or documented exchange convention before conversion to a date. The implementation must handle both timezone-aware and timezone-naive indices explicitly. It must not blindly strip timezone information.

## Missing data

Missing observations remain missing. No blanket forward-fill or interpolation is permitted. The validation and coverage layers may classify a missing date as a non-session, pre-inception date, or unexplained gap when sufficient calendar and instrument metadata exists. If the cause cannot be established, it remains unknown rather than being guessed.

## Storage

Raw provider responses and normalized datasets are separate. Normalized snapshots should use a typed, columnar format such as Parquet once the implementation selects and pins a compatible engine. Metadata and compact audit reports may remain JSON or CSV. Generated data artifacts are not committed to Git.

## Consequences

- Provider-specific field mapping is contained in adapters.
- Corporate actions remain explicit events.
- Price, adjusted-price, and total-return concepts remain distinct.
- Dataset provenance and reproducibility become testable.
- A provider can be replaced or supplemented without changing research-facing schemas.

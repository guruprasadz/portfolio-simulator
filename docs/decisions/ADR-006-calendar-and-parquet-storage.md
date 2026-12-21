# ADR-006: Exchange-calendar coverage and normalized Parquet storage

- Status: Accepted for Phase 1 implementation
- Date: 2026-12-21

## Context

A weekday-only calendar incorrectly treats exchange holidays as missing market
data. Coverage must be measured against explicit trading sessions and only
within each instrument's observed lifetime. Normalized daily bars and event
tables also need a typed, columnar persistence format.

## Decision

- Use the `exchange-calendars` package and the `XNYS` session calendar for
  the initial US-listed ETF universe. This is a shared US equity-market
  session reference, not a claim that every ETF is primarily listed on NYSE.
- Evaluate missing sessions only from the first observed session through the
  last observed session for each ticker. Dates before first observation are
  not classified as gaps. A missing expected session is a coverage gap; its
  cause remains unclassified.
- Persist normalized bars, distributions, and splits as separate Parquet
  files, partitioned by immutable retrieval snapshot and ticker.
- Keep raw Yahoo response snapshots and JSON provenance separate from
  normalized Parquet datasets.
- Use PyArrow as the Parquet engine. Write to a temporary file and atomically
  replace the destination so readers do not see a partially written file.
- Do not commit raw, normalized, or generated report files to Git.

## Consequences

- Exchange holidays are excluded from expected-session counts.
- Coverage reports are comparable and reproducible when the calendar name
  and package version are recorded.
- Each normalized dataset can be traced to its retrieval snapshot.
- The initial calendar choice must be revisited if the universe includes
  instruments with materially different trading sessions.

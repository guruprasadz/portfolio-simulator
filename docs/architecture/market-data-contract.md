# Market-data contract

This document defines the boundary between external market-data providers and the research system.

## Data layers

1. **Raw layer:** immutable provider response plus retrieval metadata.
2. **Normalized layer:** provider-independent daily observations and corporate-action events.
3. **Validated layer:** normalized data accompanied by deterministic validation results.
4. **Research input:** only explicitly approved datasets, identified by snapshot/version.

A normalized dataset must retain a reference to its raw source snapshot. Re-downloading the same date range creates a new retrieval snapshot; it must not silently overwrite provenance.

## Canonical daily bar fields

| Field | Meaning |
|---|---|
| instrument_id | Stable internal instrument key |
| ticker | Exchange-listed symbol at retrieval time |
| session_date | Exchange-local trading session date |
| open, high, low, close | Unadjusted daily OHLC observations |
| adjusted_close | Provider-adjusted close, nullable and kept separate |
| volume | Reported share/contract volume, nullable where unavailable |
| currency | Currency of the quoted instrument price |
| exchange | Listing exchange identifier |
| provider | Source provider identifier |
| snapshot_id | Retrieval snapshot that supplied the record |

The initial implementation may use ticker as the instrument key for this fixed ETF universe, but the schema must not make ticker reuse impossible to address later.

## Corporate-action event fields

### Distribution

- instrument_id, ticker, ex_date;
- amount and currency;
- provider and snapshot_id.

### Split

- instrument_id, ticker, effective_date;
- normalized split ratio;
- provider and snapshot_id.

Distribution and split events are separate from daily bars. Do not derive cash distributions from adjusted-close changes or apply split adjustments twice.

## Retrieval metadata

Each retrieval snapshot records:

- unique snapshot identifier;
- provider and adapter version;
- requested tickers, start/end bounds, and interval;
- retrieval timestamp in UTC;
- source library version where applicable;
- raw response hash or hashes;
- success/failure status and any provider warnings.

## Temporal semantics

The normalized daily observation is keyed by exchange session date. The adapter is responsible for interpreting source timestamps correctly. A timezone-aware timestamp is converted using the source exchange timezone before extracting the session date. A timezone-naive timestamp is accepted only when the adapter has an explicit documented convention for that provider response.

## Quality invariants

- Session keys are unique per instrument.
- Records are sorted by session date in persisted output.
- High is not below open, close, or low.
- Low is not above open, close, or high.
- Prices must be finite and positive when present.
- Volume must not be negative.
- Corporate-action values must be finite and satisfy the documented event convention.
- Missing fields and missing observations are reported, not silently repaired.

A validator reports violations; it does not mutate data to make the data pass.

## Calendar and coverage semantics

Expected sessions must come from an explicitly identified exchange calendar. Calendar gaps are evaluated only within the instrument's observable lifetime and requested date range. Before the instrument's first valid observation, dates are not reported as missing market data. A non-session date is not a missing observation. A missing expected session is a coverage gap, but its cause is not presumed to be a Yahoo omission without further evidence.

The initial ETF universe uses US-listed trading calendars for the ETF share classes. Foreign underlying exposure and FX risk are separate research concerns; they do not change the ETF's US listing-session key.

## Research safeguards

- No pre-inception proxy substitution.
- No blanket forward-fill or interpolation.
- No treating adjusted close as an executable price.
- No using current constituents or metadata as if they were historically point-in-time facts.
- No claim of provider completeness based only on the presence of a ticker history page.

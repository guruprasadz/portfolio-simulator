# ADR-008: Corporate-action accounting and NAV reconciliation

- Status: Accepted
- Date: 2026-12-21
- Phase: 2B

## Context

The ledger must represent corporate actions without deriving cash flows from vendor-adjusted price series. The Yahoo adapter provides distribution ex-dates, per-share amounts, and split ratios, but the normalized contract does not provide a validated payment date.

A split changes share quantity and per-share cost basis. A distribution creates an economic entitlement on the ex-date for the shares held immediately before the ex-date boundary. Cash is received later, when a supported settlement date is known.

## Decisions

1. A `DistributionDeclaration` event records a per-share amount and recognizes a receivable using the position quantity at that point in the ordered event stream.
2. The declaration event must be sequenced before ex-date trading events. This represents the position immediately before the ex-date boundary.
3. A distribution receivable contributes to NAV but is not spendable cash.
4. A `DistributionSettlement` event moves value from receivables to cash. It must occur on a later calendar date than the ex-date recognition event.
5. The engine does not infer a payment date from an ex-date. A settlement event may be emitted only when a provider or validated user-supplied source establishes the payment date.
6. Existing `DistributionEntitlement` events remain available for importing a validated total entitlement. The canonical path for per-share source data is `DistributionDeclaration`.
7. Split events multiply position quantity by the split ratio. Aggregate cost basis is unchanged, so weighted-average per-share cost basis changes inversely with the ratio.
8. Buy fills add notional to aggregate cost basis. Sell fills remove the sold fraction of the existing weighted-average cost basis.
9. NAV is calculated as cash plus marked position value plus receivables minus payables. The ledger exposes each component for independent reconciliation.
10. Adjusted-close observations are not used to create distribution cash flows. Corporate actions are represented only by explicit ledger events, preventing adjusted-close returns from generating a second distribution credit.
11. Entitlement and payable identifiers remain reserved after settlement. A later event cannot reuse an identifier and recreate the same economic item.

## Consequences

- The event ordering at the ex-date boundary is part of the accounting contract and must be explicit in the backtest event scheduler.
- Yahoo distribution payment dates remain unavailable in the current normalized contract. Until validated payment dates are added, those receivables remain outstanding and reduce spendable cash.
- Cost basis is an accounting attribute. It does not affect NAV, but it is preserved through fills and splits for auditability and later attribution.
- The current implementation is single-currency and does not model tax withholding or fund-specific distribution classifications.

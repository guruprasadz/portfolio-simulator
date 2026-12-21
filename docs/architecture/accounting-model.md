# Portfolio accounting specification

This document defines the accounting requirements. It is a design contract, not a claim that the current simulator already implements every item.

## State

At each event timestamp, the portfolio state contains cash by currency, instrument quantities, accrued distribution receivables/payables, corporate-action entitlements, transaction costs and valuation marks.

For a single-currency initial portfolio:

`NAV = cash + sum(position_quantity * valuation_price) + receivables - payables`

The ledger is the source of truth. NAV and weights are derived from ledger state, not independently edited.

## Separation of price concepts

- **Execution price:** price used to calculate the cost and quantity of a simulated fill.
- **Valuation price:** market price used to mark open positions.
- **Total-return series:** analytical series incorporating distributions according to a documented methodology.
- **Adjusted close:** vendor-provided adjusted observation; never assumed to be an executable historical price.

## Events

The accounting model must represent deposits/initial funding, orders and fills, commissions/fees, distributions, splits, valuation marks and liquidation. Each event must be immutable and traceable to its source or simulation rule.

## Invariants

- NAV reconciles to cash, marked positions and receivables/payables.
- Position quantity changes only through fills and corporate actions.
- Cash changes only through explicitly recorded events.
- A split changes quantity and per-share basis consistently without changing economic value by itself.
- A distribution creates an entitlement and later cash settlement without double counting.
- Costs reduce NAV and are recorded once.
- Long-only constraints are checked against post-trade positions.
- Every order/fill can be reconstructed from the ledger.

## Initial simplifying assumptions

The first validated engine will use one base currency (USD), daily data, long-only positions and fractional shares unless a later decision explicitly changes these assumptions. These are simulation conventions, not claims about broker execution.

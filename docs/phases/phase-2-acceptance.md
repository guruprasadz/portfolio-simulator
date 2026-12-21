# Phase 2: Deterministic portfolio accounting

## Objective

Replace the provisional price-series simulator with a deterministic, event-driven accounting engine. The ledger is the single source of truth for portfolio state. Holdings, cash, NAV, weights, turnover, costs, and performance returns must be derived from posted ledger events and valuation marks.

The initial portfolio is USD 10,000,000, long-only, unlevered, and invested in the ten configured US-listed ETFs. The default research window begins on 2007-01-01. The engine is for research and simulation only; it must not connect to a broker or submit live orders.

## Scope and delivery sequence

### Phase 2A — Ledger domain model

- [ ] Define immutable, typed event records with unique event IDs and deterministic ordering.
- [ ] Define event types for initial funding, order intent, fill, fee, distribution entitlement, distribution settlement, split, and valuation mark.
- [ ] Define a portfolio state reducer that applies events in order.
- [ ] Define cash and position state with explicit currency and instrument identity.
- [ ] Make event replay deterministic and idempotent.
- [ ] Reject invalid event transitions and impossible balances.
- [ ] Add synthetic unit tests for every event type and state transition.

### Phase 2B — Corporate actions and NAV reconciliation

- [ ] Apply splits to quantity and per-share basis without creating economic P&L.
- [ ] Recognize distribution receivables based on eligible holdings at the ex-date boundary.
- [ ] Settle receivables into cash only when a supported payment/settlement date is available.
- [ ] Keep unsettled receivables in NAV but exclude them from spendable cash.
- [ ] Do not infer payment dates from ex-dates.
- [ ] Prevent adjusted-close data from generating a second distribution credit.
- [ ] Enforce the NAV reconciliation invariant at every valuation timestamp.
- [ ] Test split, distribution, and combined corporate-action scenarios.

### Phase 2C — Execution and rebalance accounting

- [ ] Generate target orders from the strategy layer without mutating portfolio state.
- [ ] Use signals known after close on session T no earlier than the next eligible session.
- [ ] Use the next eligible session's unadjusted open as the baseline simulated execution price.
- [ ] Reject or explicitly handle missing/invalid execution prices; never silently substitute adjusted close.
- [ ] Record fills, quantities, notional, fees, and transaction costs as immutable events.
- [ ] Enforce long-only, no-leverage, and available-cash constraints after costs.
- [ ] Support fractional ETF shares in the initial simulation.
- [ ] Keep order intent, fill, and valuation marks as separate concepts.
- [ ] Add tests for delayed execution, missing prices, partial fills, costs, and cash constraints.

### Phase 2D — Backtest integration and reconciliation

- [ ] Integrate the ledger engine with the 2007-01-01 configured research window.
- [ ] Preserve the twice-monthly rebalance evaluation schedule.
- [ ] Calculate daily NAV from cash, marked positions, and unsettled receivables/payables.
- [ ] Calculate returns from consecutive NAV observations, with external cash flows treated separately.
- [ ] Report holdings, cash, receivables, fees, turnover, and NAV by session.
- [ ] Reconcile portfolio NAV independently from the event ledger in tests.
- [ ] Compare ledger total-return performance with a separately constructed adjusted-close benchmark as a diagnostic, not as an execution input.
- [ ] Add deterministic end-to-end tests with synthetic market data and no network access.
- [ ] Document known Yahoo corporate-action and payment-date limitations.

## Accounting invariants

For the initial single-currency portfolio:

NAV = cash + sum(quantity_i * valuation_price_i) + receivables - payables

The following invariants must hold:

1. The ledger is append-only. Corrections are represented by compensating events, not in-place edits.
2. Cash changes only through funding, fills, fees, distribution settlement, and explicitly modeled cash events.
3. Position quantity changes only through fills and splits.
4. A split changes quantity and per-share basis consistently and does not itself change NAV.
5. A distribution entitlement is recognized once, on the ex-date, for shares entitled immediately before the ex-date boundary.
6. An unsettled distribution is a receivable, not spendable cash.
7. A distribution settlement moves value from receivable to cash and does not create new income a second time.
8. Fees and transaction costs reduce NAV exactly once.
9. Valuation marks never create cash or alter position quantity.
10. Every state snapshot can be reconstructed by replaying the ordered event stream.
11. All quantities and monetary values must be finite. Invalid events fail loudly.
12. The engine must not use future information to determine orders, fills, or valuations.

## Initial simulation conventions

- Base currency: USD.
- Initial capital: USD 10,000,000.
- Universe: SPY, IWM, EFA, EEM, VNQ, AGG, IEF, TIP, GLD, DBC.
- Start date: 2007-01-01.
- Position direction: long-only.
- Leverage: disabled.
- Fractional shares: enabled.
- Valuation: daily close.
- Baseline execution: next eligible session open after the signal is known.
- Rebalance evaluation: twice monthly; evaluation does not imply that a trade must occur.
- Transaction cost: explicit configurable model; initial baseline may use the configured 5 bps on traded notional, charged once per fill.
- External cash flows: none after initial funding in the first implementation.

## Distribution data limitation

The current Yahoo adapter records distribution ex-dates and amounts, but the available normalized contract does not establish a reliable payment date. The engine must not invent one or treat an ex-date as a payment date.

Until a validated payment date is available, the engine will retain the distribution as a receivable. The receivable contributes to NAV but is not available to fund purchases. This conservative treatment can create cash drag relative to a real reinvested portfolio. The limitation must be visible in reports and documented. We can extend the provider contract later if a source supplies validated payment dates.

## Explicit non-goals

- Live trading, broker connectivity, or order routing.
- Margin, short selling, derivatives, or leverage.
- Intraday execution simulation.
- Market impact and participation-rate models in this phase.
- Multi-currency cash accounting; foreign underlying exposure remains an ETF-level economic risk.
- Tax-lot accounting or investor-specific taxation.
- ML return forecasting or regime classification.
- Treating vendor adjusted close as an executable price.

## Exit gate

Phase 2 is complete only when all four sub-phases pass their acceptance tests, the ledger replay is deterministic, NAV reconciles at every valuation timestamp, corporate actions are not double counted, execution respects information timing, and end-to-end tests pass without network access. The old price-only simulator must no longer be the production backtest path.

# ADR-007: Event-sourced portfolio accounting

- Status: Proposed
- Date: 2026-12-21
- Phase: 2 — Deterministic portfolio accounting

## Context

The current price-series simulator directly mutates cash and shares while iterating over a price matrix. It does not provide an auditable event history for fills, distributions, splits, fees, or valuation marks. It is explicitly a scaffold and cannot serve as the accounting source of truth.

The research platform needs reproducible portfolio state, correct corporate-action treatment, and an auditable explanation for every change in cash, quantity, and NAV.

## Decision

Adopt an append-only event ledger and a deterministic state reducer.

The reducer replays ordered immutable events to derive cash, positions, receivables, payables, and portfolio state. Daily valuation marks are applied separately from execution fills. NAV is calculated from state and never independently mutated.

Initial event families:

- Funding: initial portfolio capital.
- Order intent: desired instrument, side, quantity or notional, and decision timestamp.
- Fill: executed quantity, unadjusted execution price, timestamp, and source order.
- Fee: explicit commission or transaction-cost amount.
- Distribution entitlement: instrument, ex-date, eligible quantity, per-share amount, currency, and receivable amount.
- Distribution settlement: settlement of an existing receivable into cash.
- Split: effective date and normalized split ratio.
- Valuation mark: instrument, session, valuation price, and source snapshot.

Events have unique IDs and deterministic sequence/order semantics. Replaying the same valid event stream must produce identical state. Corrections use compensating events.

## Accounting policy

For the initial USD-only model:

NAV = cash + marked_positions + distribution_receivables - payables

An unsettled distribution is included in NAV but is not spendable cash. A distribution settlement transfers value from receivable to cash without recognizing income again. The system must not infer a payment date from an ex-date.

Splits alter quantity and per-share basis while preserving economic value at the split boundary. Fees reduce cash and NAV once. Valuation marks do not change cash or quantity.

## Execution policy

A signal computed using information available after session T cannot execute at T's close. The baseline simulated fill is at the next eligible session's unadjusted open. Adjusted close is reserved for total-return diagnostics and must never be used as a fill price.

Missing execution prices must produce an explicit rejected/unfilled order or a documented fallback policy. Silent substitution is prohibited.

## Consequences

Positive:
- Full audit trail for every state transition.
- Deterministic replay and reproducible backtests.
- Explicit corporate-action and cost accounting.
- Clear separation of decision, execution, and valuation time.

Costs:
- More domain types and tests than a vectorized price-only simulation.
- Distribution payment dates are not currently validated in the Yahoo data contract. Until supported, distributions remain receivables and are excluded from spendable cash, which can create conservative cash drag.
- The first release is single-currency and does not model tax lots, market impact, or broker-specific execution.

## Alternatives considered

1. Continue using adjusted-close return matrices. Rejected because it cannot faithfully represent executable prices, cash, fills, costs, and corporate-action entitlements.
2. Mutate daily cash and positions without a ledger. Rejected because state changes are difficult to audit and replay.
3. Use a third-party portfolio accounting engine. Deferred because the initial domain is narrow and deterministic behavior is central to the research platform.

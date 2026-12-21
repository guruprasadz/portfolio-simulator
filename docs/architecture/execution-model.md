# Execution and timing specification

## Look-ahead prevention

A signal calculated from information available at the close of session T cannot be filled at that same close unless the model explicitly proves the signal was available before the relevant order cutoff. The baseline convention is:

1. Observe completed session T data.
2. Calculate and validate target weights after T close.
3. Create orders for the next eligible session T+1.
4. Simulate fills using a declared T+1 execution reference.
5. Apply costs and update holdings/cash.
6. Mark the portfolio using the declared valuation convention.

## Baseline execution convention

For the first research-grade daily model, use next-session open as the execution reference when reliable open data is available. If unavailable, the run must fail or use an explicitly selected alternative execution policy; it must not silently fall back to adjusted close.

## Cost model

Costs are separate components: commissions/fees, half-spread or spread proxy, slippage and market impact. The initial MVP may use a configurable proportional cost as a clearly labelled placeholder. A single basis-point assumption is not institutional execution modelling.

## Order sizing

Orders are derived from pre-trade NAV, current quantities, target weights and the selected execution/valuation prices. The model must define whether target weights are measured before or after transaction costs and how residual cash is handled.

## Required tests

Tests must establish that a signal cannot trade on the same close, transaction costs reduce NAV exactly once, fills update cash and quantity consistently, and missing execution prices cause a controlled failure.

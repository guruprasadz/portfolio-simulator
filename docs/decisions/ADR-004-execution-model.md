# ADR-004: Next-session execution baseline

- Status: Accepted for initial research baseline
- Context: Signals computed using a completed daily close are not generally available for execution at that same close.
- Decision: Compute signals after session T and execute no earlier than the next eligible session. Use next-session open as the baseline reference when available, with explicit costs and missing-price behavior.
- Consequences: Backtests will differ from same-close simulations. The execution policy is configurable and recorded with every experiment.

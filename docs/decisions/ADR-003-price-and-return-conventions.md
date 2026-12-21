# ADR-003: Separate executable prices from total returns

- Status: Accepted
- Context: Vendor adjusted-close series are not historical tradable prices. Treating them as execution prices corrupts quantities, notionals and costs.
- Decision: Keep raw OHLC prices, corporate actions and analytical total-return series distinct. Execution uses an explicitly declared market-price field. Total-return calculations must document distribution reinvestment and split treatment.
- Consequences: The accounting engine must model corporate actions and cash flows. Existing backtests using adjusted close as a fill price are provisional and must not be interpreted as valid simulation results.

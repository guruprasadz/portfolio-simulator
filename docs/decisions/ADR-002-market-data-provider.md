# ADR-002: Initial market-data provider

- Status: Accepted provisionally
- Context: The MVP needs accessible daily ETF history for prototyping and a provider audit.
- Decision: Start with Yahoo Finance through yfinance, preserving raw responses and recording retrieval metadata.
- Consequences: Coverage, adjustment behavior, reliability and usage terms must be evaluated. This choice is not a claim of institutional-grade data or commercial redistribution rights. Add another provider only to close measured gaps.

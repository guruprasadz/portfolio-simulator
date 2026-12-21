# ADR-001: Python modular monolith

- Status: Accepted for MVP
- Context: Daily-frequency research over a small ETF universe does not justify distributed services.
- Decision: Use a typed, testable Python package with clear module boundaries.
- Consequences: Fast iteration and low operational complexity. CPU and memory limits will be measured before considering parallel or distributed execution.

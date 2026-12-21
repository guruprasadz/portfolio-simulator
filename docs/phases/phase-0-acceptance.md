# Phase 0 acceptance criteria

Phase 0 establishes engineering controls and documents contracts. It does not certify the current accounting engine as research-grade.

## Required deliverables

- [ ] Modular package boundaries documented.
- [ ] Price, return, accounting and execution conventions documented.
- [ ] Python CI runs on supported Python versions.
- [ ] Ruff lint and pytest run in CI.
- [ ] Configuration validation has deterministic tests.
- [ ] Synthetic fixtures are used for tests; tests do not require Yahoo or network access.
- [ ] Raw market data, credentials and generated reports are excluded from Git.
- [ ] Existing adjusted-close execution limitation is clearly disclosed.

## Exit gate

Phase 0 is complete only when CI is green and a code review confirms the architecture and specifications are internally consistent. Phase 1 can then begin. Portfolio performance must not be presented as validated until the accounting and data phases pass their own gates.

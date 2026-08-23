---
name: tdd-engineering-workflow
description: Implement an accepted frontend, backend, integration, or internal change with scoped test-first development and risk-based functional, regression, integration, contract, smoke, and end-to-end evidence. Stop when requested observable behavior is absent from the accepted specification.
---

# TDD Engineering Workflow

Implement only accepted behavior and preserve the host project's architecture, directories, tools, and conventions.

## Workflow

1. Verify that the change and its requirement source are accepted. Inspect the specs, contracts, tasks, generated-file ownership, current implementation, and existing tests. If `.codegraph/` exists, use it before text search to locate symbols, callers, data flow, tests, and impact paths; never initialize it automatically.
2. Build a scope ledger from accepted scenario IDs, contract clauses, and existing behaviors at risk. Resolve every requested behavior to that ledger. Return missing or conflicting behavior to specification; do not invent tests for unapproved features or omit awkward accepted scenarios.
3. Before production code, create a small ordered test inventory. Map every accepted scenario to functional evidence and identify required regression, integration, contract, smoke, and end-to-end evidence using [references/test-policy.md](references/test-policy.md). Prefer the lowest layer that proves each risk and do not duplicate the same assertions across layers.
4. For each smallest inventory item, repeat **Red → Green → Refactor** before starting the next:
   - **Red:** write and run one focused test. Confirm it fails because the intended behavior is absent or defective, not because of setup, imports, syntax, or an unrelated failure.
   - **Green:** make the smallest production change that passes that test, then run the focused test again.
   - **Refactor:** improve production and test structure only while the focused and nearby regression tests remain green. Never weaken an assertion to obtain Green.
5. Run verification in fast-feedback order: affected focused tests, affected regression suites, integration and contract tests, build and static checks, assembled smoke tests, then required end-to-end journeys. A failure stops completion; do not hide it with retries, skipped tests, snapshots blindly updated, or reduced assertions.
6. Compare the final diff and test inventory with the scope ledger. Every accepted scenario must have evidence, every new test must cite an accepted scenario/contract or an existing behavior at risk, and no production behavior may exist without either source. If CodeGraph is initialized, synchronize it and inspect affected paths after source changes.

Do not claim TDD if production code preceded its failing test. Tests must be deterministic, isolated, independently runnable, and based on controlled data, time, randomness, network, and external state. Test user-visible behavior through roles, labels, text, and supported interactions rather than component internals, CSS structure, or private functions.

Functional and regression evidence are mandatory for every behavioral change; assembled smoke evidence is mandatory for every deployable delivery. End-to-end evidence is mandatory when the accepted value depends on an assembled user or system journey; internal-only changes must not fabricate a UI journey. Integration and contract evidence are mandatory whenever the change crosses the corresponding real boundary. Manual checks and a coverage percentage never replace these tests.

Read [references/change-classification.md](references/change-classification.md) when deciding whether work must return to specification or applying maintainability and generated-file rules. Read [references/test-policy.md](references/test-policy.md) before constructing the test inventory or deciding which test types are required.

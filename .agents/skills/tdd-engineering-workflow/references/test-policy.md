# Test evidence policy

## Scope ledger

Create the test inventory from only three sources:

- accepted scenario or requirement IDs;
- accepted API, event, environment, persistence, or UI contract clauses;
- existing behavior on an affected path that could regress.

Each new test names one of those sources in its title, comment, or nearby test grouping when the connection is not obvious. Reject an unmapped test as scope expansion. Reject an accepted scenario without evidence as scope reduction. Test infrastructure may support the approved evidence but must not introduce product behavior.

## Required evidence

| Evidence | Requirement | What it proves |
|---|---|---|
| Functional | Always for behavioral changes | Every accepted success, empty, validation, error, authorization, accessibility, or recovery scenario behaves as specified at the lowest sufficient layer. |
| Regression | Always | Existing affected suites still pass. A defect gets a focused test that fails before the fix. New functional tests remain as regression protection after Green. |
| Integration | When code crosses a database, framework, filesystem, queue, process, or owned service boundary | Serialization, persistence, routing, migrations, configuration, and adapter wiring work against the real boundary. |
| Contract | When a consumer/provider or configuration contract is added or changed | Both sides agree on the accepted shape and semantics; schema validation alone does not prove runtime wiring. |
| Smoke | Always for a deployable delivery | The assembled artifact starts, health/readiness succeeds, and the changed critical entrypoint completes one shallow success check. Smoke is narrow and must not reproduce the functional suite. |
| End-to-end | When accepted value depends on an assembled user or system journey | The smallest critical journey works from its real public entrypoint through the owned components and back to an observable result. |

For a user-facing full-stack feature, run at least one end-to-end happy path for each changed critical journey. Add an end-to-end failure or recovery path only when that behavior depends on the assembled chain and cannot be proved faithfully at a lower layer. For an internal-only change, use the real integration boundary and existing system smoke test instead of inventing a browser journey.

Add focused security, concurrency, resilience, performance, compatibility, migration, or accessibility evidence when an accepted requirement, contract, or impacted existing behavior creates that risk. Do not add these categories merely to make the inventory look comprehensive.

## Layer selection

- Put business rules and edge cases in unit or component tests.
- Put rendered UI states and interactions in component tests using user-facing roles, labels, text, and actions.
- Put database queries, migrations, HTTP routing, serialization, and adapters in integration tests using controlled real dependencies.
- Put only cross-component confidence in end-to-end tests. Do not repeat every lower-level permutation there.
- If a high-level test finds a defect not caught below, first reproduce it at the lowest layer capable of proving the cause, then keep the high-level test only when it adds boundary confidence.

The names of test categories vary across communities. Classify by scope and boundary, not filename or framework label. A test double cannot prove the boundary it replaces.

## TDD inventory and sequence

Before implementation, list the evidence in execution order:

1. source scenario or contract;
2. observable assertion;
3. lowest sufficient layer;
4. focused Red command;
5. broader regression or boundary command;
6. smoke or end-to-end command when required.

Then execute one smallest Red-Green-Refactor loop at a time. Do not batch all tests before implementation or write production code for several untested behaviors at once. Preserve the first meaningful Red result and the focused Green command for later verification reporting.

## Reliability rules

- Every test must run alone and in any order. It owns and cleans up its database records, files, browser state, sessions, ports, processes, and environment overrides.
- Control clocks, time zones, randomness, generated identifiers, external network responses, and third-party services. Do not call uncontrolled third-party systems from deterministic tests.
- Wait on observable conditions with the framework's supported polling or web-first assertions. Do not use arbitrary sleeps.
- Treat a flaky test as a defect in the test or product. Diagnose and fix its state, timing, or isolation problem; retries may collect diagnostics but cannot turn failure into PASS.
- Prefer explicit state assertions over large snapshots. Review an intentional snapshot change against the accepted behavior; never update snapshots merely to make a test pass.
- Keep test data minimal and readable. Do not share mutable fixtures between tests or depend on execution order.

## Completion gate

Completion requires all applicable evidence above, plus the project-owned lint, type, build, migration, security, contract, and delivery commands. When required evidence has no harness, add the smallest conventional harness within the authorized implementation scope and update the lockfile; do not add product behavior. Report an unavailable external environment or a harness that cannot be added within scope as BLOCKED, not PASS. Do not replace scenario evidence with an arbitrary coverage target; coverage can reveal untested code but cannot approve behavior.

## Community basis

- Martin Fowler, Test-Driven Development: <https://martinfowler.com/bliki/TestDrivenDevelopment.html>
- Martin Fowler, Test Pyramid: <https://martinfowler.com/bliki/TestPyramid.html>
- Ham Vocke, The Practical Test Pyramid: <https://martinfowler.com/articles/practical-test-pyramid.html>
- Testing Library, Guiding Principles: <https://testing-library.com/docs/guiding-principles/>
- Playwright, Best Practices: <https://playwright.dev/docs/best-practices>
- Google Testing Blog, Test Sizes: <https://testing.googleblog.com/2010/12/test-sizes.html>
- pytest, Flaky tests: <https://docs.pytest.org/en/stable/explanation/flaky.html>

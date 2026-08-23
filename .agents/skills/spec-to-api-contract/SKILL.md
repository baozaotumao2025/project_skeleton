---
name: spec-to-api-contract
description: Derive or validate a frontend-backend API contract from accepted product requirements before implementation. Use when an accepted change crosses a service boundary; do not use to invent product behavior or implement application code.
---

# Spec to API Contract

Treat the accepted PRD as the sole source of approved product behavior. A change proposal may describe a delta, but it does not silently override the PRD.

## Workflow

1. Locate the accepted requirements and their scenario or acceptance identifiers. Confirm identifiers are unique and each scenario describes observable, testable preconditions, action, and outcome. If acceptance status or behavior is ambiguous, stop, record the required clarifications in the project's change-artifact location, and do not generate a guessed contract.
2. Inspect the project's existing API specification, naming, versioning, authentication, error, pagination, and generation conventions. Reuse them.
3. Identify only behaviors that cross the frontend-backend or service boundary. Do not create endpoints for client-only behavior.
4. Derive the smallest contract that satisfies each applicable scenario: stable operation identifier, transport and address, inputs, outputs, errors, authorization, and compatibility constraints where required. Define field presence, type, format, nullability, defaults, bounds, and unknown-field behavior when the schema format supports them.
5. Validate syntax, references, identifier uniqueness, structural rules, accepted-scenario coverage, and compatibility with the project's existing formatter, linter, parser, diff, or generator. Report uncovered scenarios and unsupported checks instead of installing speculative tooling.

Do not edit production implementation while using this skill. Do not guess missing domain rules, expose secrets, or treat an API schema as proof that user behavior works.

Read [references/derivation-and-validation.md](references/derivation-and-validation.md) when deciding whether behavior needs an API operation or when reviewing compatibility and completeness.

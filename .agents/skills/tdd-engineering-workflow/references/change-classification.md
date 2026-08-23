# Change classification and test selection

## Classification

- **Observable behavior:** user-visible interaction, validation, state transition, authorization, persistence, response, accessibility behavior, or externally visible side effect. It needs an accepted requirement and a behavioral test.
- **Contract change:** boundary shape or semantics change. Update the accepted contract before implementation and add consumer/provider evidence as applicable.
- **Behavior-preserving refactor:** no approved behavior changes. Pin current behavior with focused tests when regression risk warrants it.

If classification is mixed, split the work and apply the strictest rule to each part.

## Lowest sufficient test layer

- Unit: isolated domain rule or transformation.
- Component: rendered interaction or local UI state.
- Integration: collaboration with a database, framework, filesystem, queue, or service adapter.
- Contract: consumer/provider agreement at a boundary.
- End-to-end: critical behavior whose value depends on the assembled delivery path.

Choose by observable risk, not by a fixed test pyramid quota. A test double cannot prove configuration, serialization, routing, persistence, or deployment wiring that it replaces.

The required evidence matrix, isolation rules, and execution order live in [test-policy.md](test-policy.md). Do not interpret “lowest sufficient layer” as permission to omit mandatory regression, assembled smoke, or a required end-to-end journey; those prove different risks.

## Maintainability invariants

- Reuse the project's existing patterns, standard library, and installed dependencies. Add a dependency only when necessary and update the project's lock mechanism.
- Define each business rule once. The authoritative service boundary performs final validation; clients may provide immediate feedback without becoming the sole validator.
- Keep boundary DTOs separate from persistence models and map transport data before it enters domain or feature logic.
- Make persistent-schema changes through the project's auditable migration mechanism; do not rely only on startup-time schema creation.
- Preserve diagnostic context in errors without logging secrets, complete environments, or unnecessary user data.
- Update the relevant maintained documentation when changing directory responsibilities, public contracts, configuration, or operating procedures.
- Do not substitute an arbitrary coverage percentage for scenario, boundary, error, and persistence-path evidence.

## Generated-file ownership

Inspect the repository's generator markers and ownership rules before editing generated or generator-managed files. Keep business behavior out of bootstrap templates. If an accepted feature must replace a managed application entry point, report the ownership conflict and follow the repository's explicit override process; do not modify the generator merely to make its bootstrap verification pass.

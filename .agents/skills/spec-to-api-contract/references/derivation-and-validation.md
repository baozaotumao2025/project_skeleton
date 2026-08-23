# Derivation and validation

## Boundary decision

- Create an operation only when data or an action must cross a process or service boundary.
- Keep presentation, local interaction, and purely client-side state out of the API.
- A server-side rule still needs implementation and test coverage even if it introduces no new endpoint.

## Minimum contract

For each operation, capture the source requirement ID, stable operation ID, transport and address, inputs, success output, relevant failure outputs, and authorization rule. Add pagination, idempotency, concurrency, events, or compatibility policy only when the requirement or existing platform needs them.

Derive resources and boundaries from requirement nouns, operations from actions, and validation, state transitions, and failures from rules and scenarios. Scenarios describe business outcomes; transport choices must not expand product behavior.

Use the project's native contract format. For an existing OpenAPI project, preserve its supported version and conventions. For a new REST contract with no established version, prefer OpenAPI 3.1 unless project constraints require another choice. Do not maintain a second handwritten API definition beside the machine-readable source.

Confirm that the contract covers every applicable accepted OpenSpec scenario and does not introduce behavior absent from those scenarios.

Validate schema syntax and structure, resolved references, operation-ID uniqueness, field constraints, and scenario coverage. Mark missing evidence as pending rather than inferring completion.

Use the project's native schema format and generators. Treat breaking changes as unresolved unless the accepted requirement and project compatibility policy explicitly allow them.

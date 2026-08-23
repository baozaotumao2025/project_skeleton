# Documentation impact routing

Classify impact from the approved change and the implementation, then update the existing authoritative document for that subject.

| Changed maintained surface | Durable documentation target |
|---|---|
| Developer setup, local commands, dependency prerequisites | `docs/development.md` or the project-declared development guide |
| Runtime topology, module ownership, cross-service data flow | `docs/architecture.md` or the project-declared architecture guide |
| Build, environment variables, ports, migrations, containers, startup, health, persistence, backup or operational deployment | `docs/deployment.md` or the project-declared deployment guide |
| Secret ownership, runtime injection, required-value failure, rotation or leak response | `docs/secret-management.md` or the project-declared security operations guide |
| Recurring diagnosis or operator procedure | Existing operations or troubleshooting guide |
| Public API use by project consumers | Existing API-use guide; the OpenAPI contract remains authoritative for the schema |
| End-user workflow exposed by the delivered product | Existing user guide when the project maintains one |

Do not create a document merely because a row exists. If the change does not alter an existing documented interface and creates no durable operational procedure, return `documentation impact: none`.

## Required evidence

For every changed document, report:

- the approved change statement or contract that caused the update;
- the implementation or configuration source that proves the current value;
- the safe command or deterministic check used to validate it, when applicable.

When there is no impact, name the surfaces reviewed and why their documented behavior remains unchanged. Delivery verification must repeat this classification rather than trusting conversational memory.

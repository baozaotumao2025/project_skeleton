# Gate selection

Select gates from the changed behavior and delivery target:

| Risk or artifact | Evidence |
|---|---|
| Domain logic | focused unit tests plus affected suite |
| User interaction | component or end-to-end scenario |
| Service boundary | schema/lint plus consumer-provider or integration test |
| Configuration | startup/config validation in each applicable environment class |
| Production frontend artifact | production build and serving check |
| Containerized delivery | image build, startup, readiness, and required service-path check |
| Sensitive configuration | project secret gate, runtime-only disposable injection, frontend/image absence, redacted evidence, and fail-closed missing-value check |
| Cross-origin access | browser or equivalent preflight/credential evidence |
| Persistence | restart or round-trip evidence when durability is required |
| Persistent schema change | migration creation, forward execution, and project-supported consistency check |
| Generator-managed skeleton | bootstrap/readiness check before feature work; after intentional entry-point replacement, report the expected ownership difference rather than changing the generator |
| Durable documented interface or procedure | affected project document updated and cross-checked against current code, configuration, contract, and supported commands |

Mocked tests verify code decisions; they do not verify replaced boundaries. Require a real-boundary check only where the accepted behavior or delivery topology depends on that boundary.

Use the project's designated verification artifact when one exists; otherwise return a compact report containing:

1. accepted OpenSpec change and applicable contract version or identifier;
2. scenario coverage and implementation evidence;
3. exact Red/Green and verification command/check where applicable;
4. result (`PASS`, `FAIL`, or `BLOCKED`) and failure evidence;
5. production build, migration, container, proxy, CORS, readiness, persistence, and end-to-end results when applicable;
6. documentation impact, changed dependencies, generated-file conflicts, skipped checks, and known limitations.

Overall status is the worst required result. Optional checks must be labeled optional and cannot cancel a required failure.

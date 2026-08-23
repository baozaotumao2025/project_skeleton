---
name: delivery-verification
description: Verify an implemented change against accepted behavior, API and environment contracts, and the project's delivery boundary. Use before delivery or lifecycle archival to produce an evidence-based pass/fail report.
---

# Delivery Verification

Build the verification plan from accepted scenarios, applicable contracts, and commands already defined by the project. Lifecycle or AI review supplements deterministic checks; it does not replace them.

## Workflow

1. Confirm accepted scenario identifiers are unique and execute deterministic evidence for every applicable scenario and contract obligation. Report uncovered or pending behavior as a blocker.
2. Discover the project's supported lint, type, unit, component, integration, contract, migration, production-build, container, and end-to-end commands. Run only the layers relevant to the change and delivery target.
3. Independently classify durable documentation impact from the approved change and current implementation. Verify affected documents were updated by `$project-documentation`, or record why no update applies; a missing or contradictory required document blocks delivery.
4. Verify the actual delivery boundary. When required, exercise the real user entry point and service path rather than mocks; check proxying, CORS, readiness, persistence, and production artifacts only when applicable.
   Run the project secret-delivery entrypoint for repository and built artifacts. When the environment contract contains sensitive values, use `$secret-delivery-safety` to verify runtime-only injection with disposable test values and ensure reports and logs remain redacted.
5. Record each exact command, environment assumptions, Red/Green evidence when TDD applies, documentation result, and concise failure evidence. Include changed dependencies, generated-file conflicts, and known limitations. Do not hide skipped or unavailable checks.
6. Return `PASS` only when every required gate passes. Any failed, missing, or untraceable required gate blocks delivery or archival.

Do not alter production code to make verification appear green.

Read [references/gate-selection.md](references/gate-selection.md) when selecting proportionate gates, distinguishing mocked checks from real-boundary evidence, or preparing the verification report.

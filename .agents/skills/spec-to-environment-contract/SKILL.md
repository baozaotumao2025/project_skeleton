---
name: spec-to-environment-contract
description: Derive or validate development, test, and production environment contracts from accepted requirements and the host project's configuration model. Use for configuration, proxy, CORS, container, service-address, or secret-boundary changes.
---

# Spec to Environment Contract

Derive environment needs from accepted behavior and the project's real configuration readers. Do not use a sample stack or directory layout as a universal template.

## Workflow

1. Locate accepted requirements and inspect existing configuration readers, examples, build settings, proxy rules, container definitions, and deployment conventions.
2. Classify every value by consumer and lifecycle: browser-visible, build-time, application runtime, infrastructure runtime, or secret. Create an environment variable only for a value that legitimately varies between deployments or must be injected externally.
3. Define the minimum variables and routing rules needed for development, test, build, and production. State ownership, required/optional status, sensitivity, safe example, validation, source, read phase, purpose, and failure behavior.
4. Resolve public versus internal addresses, same-origin proxying, CORS, service discovery, and secret injection only where applicable.
5. Check names against actual readers and deployment files. Report stale, duplicated, unsafe, undocumented, or unconsumed configuration. Verify applicable startup, health, persistence, and service-discovery relationships.
6. If any value is sensitive, use `$secret-delivery-safety` to validate its consumer, lifecycle, injection source, safe example, failure behavior and delivery gates before the contract is approved.

Never read, print, copy, or commit real `.env` contents or secret values, and never place secrets in browser/build-time variables. Prefer safe example files and the project's existing secret mechanism. Tests must use explicit test configuration or dependency overrides rather than a developer's real `.env`. Do not modify application behavior under the guise of configuration.

Read [references/environment-boundaries.md](references/environment-boundaries.md) when classifying variables or choosing proxy and CORS boundaries.

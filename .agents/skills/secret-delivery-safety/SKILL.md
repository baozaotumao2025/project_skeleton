---
name: secret-delivery-safety
description: Design, install, or verify secret-safe delivery boundaries so credentials stay out of source control, frontend artifacts, build arguments, images, logs, and reports. Use when a change introduces sensitive configuration, when setting up delivery gates, or before container delivery; do not use it to create, retrieve, rotate, or expose real secret values.
---

# Secret Delivery Safety

Keep image construction and secret injection separate. A built artifact must be environment-independent; the deployment environment injects backend secrets at container runtime.

## Safety invariants

- Never read, print, copy, generate, approve, or commit a real secret. Inspect names, sources, consumers, lifecycle, and file structure—not values.
- Treat every browser-visible or `VITE_*` value as public. A browser must call a trusted backend when a third-party API requires a secret.
- Reject sensitive Docker `ARG`, Dockerfile `ENV`, frontend build variables, committed `.env` files, and secrets embedded in images or generated assets.
- Keep committed examples empty or obviously non-secret. Store actual production files outside the checkout with restricted permissions, or use a platform secret manager.
- Redact findings. Report file and rule identifiers, never the matched value or full offending line.
- Verification uses unique disposable probe values or test credentials, never production credentials.

## Workflow

1. Read the approved change, environment contract, actual configuration readers, examples, Dockerfiles, Compose files, ignore rules, deployment documents, and verification entrypoints. Do not open real `.env` or secret files.
2. Classify each configuration name by consumer and lifecycle. Sensitive values must be backend/infrastructure runtime inputs with an explicit external source and failure behavior.
3. During workflow setup, require this Skill to have been placed in an available `.agents/skills/` or user Skill directory by a human. Do not install or copy the Skill. Generate or verify only the project-local deterministic secret check, and route baseline quality and container delivery through it. Preserve existing scripts unless replacement is explicitly authorized.
4. During contract work, validate the secret declarations and produce only safe example names and injection structure. If a sensitive value would reach the browser or build, stop and return to contract/design.
5. During implementation, require fail-closed configuration validation, log redaction, and tests using fake values. Do not add a generic secret abstraction when the platform or existing settings model already injects runtime environment variables.
6. During documentation, explain who provisions secrets, where they live, how the container receives them, how absence fails, and how rotation works. Do not include values or commands that dump environments.
7. During delivery verification, run repository, example, frontend-artifact, Dockerfile and image checks. A required check that fails or cannot run blocks PASS; optional external scanners must be labeled accurately.

Read [references/contract-and-gates.md](references/contract-and-gates.md) when defining contract fields, project files, deterministic gates, production injection, or incident handling.

## Completion

Report the classified sensitive names, modified examples and docs, exact checks run, skipped optional scanners, and pass/fail result. Success requires the project-local checks to run independently of this Skill directory and without exposing values.

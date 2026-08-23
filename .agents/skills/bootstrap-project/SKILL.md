---
name: bootstrap-project
description: Prepare, initialize, inspect, or verify this repository before the first business feature is developed. Use when Codex needs to turn the placeholder full-stack skeleton into a runnable project, decide bootstrap options, configure uv or the frontend toolchain, establish environment contracts, add the health-check slice, initialize persistence or migrations, configure quality gates or containers, or determine whether the repository is ready for feature work.
---

# Bootstrap Project

Bootstrap the repository through a configuration-driven workflow. Keep decisions in `project.config.toml`; do not let scripts infer missing choices.

Read `references/bootstrap-workflow.md` before operating the workflow. Treat it as the canonical stage and mode contract for humans and AI assistants.

## Workflow

1. Run `scripts/configure_project.py` in a terminal to open the interactive TUI. Show current, default, and recommended values for every field. Use `--dry-run` for a non-interactive preview, or `--apply` with repeated `--set section.key=value` arguments for automation.
2. Run `scripts/doctor.py` before proposing or applying changes.
3. Run `scripts/validate_config.py project.config.toml` and stop on any error.
4. Before the first business feature, run `scripts/bootstrap.py --check` to compare the repository with the exact configured bootstrap baseline. Do not use this command as a drift check after generated files become project-owned.
5. Run `scripts/bootstrap.py --dry-run` and show the planned stages before mutation.
6. Stop after dry-run. The user must run `scripts/approve_config.py` in their own interactive terminal. It displays the file through `$PAGER`, then lets the user approve, edit only that file in `$EDITOR`, review again, or quit. Respect `$EDITOR`; if its command is unavailable, stop and show a one-command `EDITOR=vi ...` retry without silently changing editors. Never run the approval command or create/edit its approval file on the user's behalf.
7. After the user reports approval, use `scripts/bootstrap.py --apply --force`. Apply must reject missing or stale approval before writing project files.
8. Run `scripts/verify.py` immediately after bootstrap changes and before the first business feature. Once feature development starts, use the project-owned workflow check, `scripts/verify.sh`, and `scripts/verify-delivery.sh`; normal manifest, source and container evolution must not be judged against bootstrap templates.
9. Read `references/readiness-review.md` only when interpreting the verification report.

## Safety rules

- Treat `--check` as the default mode.
- `--check` and `scripts/verify.py` validate the exact pre-feature bootstrap baseline. A mismatch after feature work is expected ownership drift, not permission to overwrite project files; use project-owned verification instead.
- When `project.config.toml` exists, load it as the current state and clearly state that current values override versioned defaults.
- Treat a semantically unchanged configuration as an idempotent no-op; do not rewrite the file.
- In non-interactive mode, require `--force` before replacing an existing configuration with changed values. In TUI mode, show changed keys and require confirmation.
- Never overwrite a non-placeholder file without explicit user approval and `--force`.
- Recognize placeholders only by the explicit `bootstrap-project:placeholder` marker (or the strict JSON placeholder object); ordinary comments are human content, not overwrite permission.
- The structure stage may create missing paths but must never alter an existing file, even with `--force`.
- Never generate real secrets. Create names and safe examples only.
- Never execute `scripts/approve_config.py` or modify `.bootstrap/approvals/`. Human approval is required even when the user asks to complete every initialization step in one request.
- Keep defaults and recommendations in separate versioned assets. Do not let the model invent either value at runtime.
- Keep the frontend framework and its approved baseline versions in `project.config.toml`; manifest generators must not hide those decisions as hard-coded dependency versions.
- Never commit `.venv/`, dependency caches, real `.env` files, logs, temporary files, or runtime data.
- Generate `uv.lock` with uv; never hand-edit it.
- Preserve the layer and directory rules in the repository `AGENTS.md` files.
- Stop at the first failed stage. Do not report later stages as successful.
- Require every `init_* --apply` script to perform post-write validation and return nonzero when generated content cannot be read back exactly.

## Conditional references

- Read `references/bootstrap-workflow.md` before choosing or explaining a bootstrap command.
- Read `references/environment-contract.md` when defining or changing environment variables.
- Read `references/persistence-selection.md` when the persistence adapter or migration approach is undecided.
- Read `references/troubleshooting.md` only after a script reports a failure.

## Resources

- `assets/project.config.example.toml` is the versioned configuration example.
- `assets/project.config.recommended.toml` contains the versioned recommended value for every configuration field.
- `assets/project.config.guidance.json` contains the right-pane description and examples for every TUI field.
- `references/bootstrap-workflow.md` is the canonical human/AI operating sequence and mode contract.
- `scripts/configure_project.py` provides an interactive TUI plus deterministic, idempotent non-interactive creation and updates.
- `scripts/init_structure.py` aggregates the configured targets of the existing generators, creates the complete directory tree, and writes syntax-valid purpose-labelled placeholders for missing managed files.
- `scripts/doctor.py` checks required tools and configuration without mutation; missing `AGENTS.md`, `frontend/`, or `backend/` are warnings before the first structure stage.
- `scripts/validate_config.py` validates the configuration contract.
- `scripts/init_manifests.py` generates and checks the backend and frontend dependency manifests before dependency installation.
- `scripts/init_repository.py` generates and checks the Git ignore rules, repository guidance, and baseline project documentation.
- `scripts/init_frontend.py` generates and checks React, Vite, Tailwind, ESLint, type-check, and test configuration.
- `scripts/init_backend.py` generates and checks backend framework configuration without business logic.
- `scripts/init_environment.py` generates and checks safe `.env.example` contracts.
- `scripts/init_persistence.py` generates and checks replaceable persistence and migration infrastructure.
- `scripts/init_health_slice.py` generates and checks the minimal cross-stack health slice.
- `scripts/init_containers.py` generates and checks delivery configuration from explicit provisioning choices.
- `scripts/generator_support.py` enforces shared overwrite protection and post-write validation.
- `scripts/bootstrap.py` plans and orchestrates the structure, content, dependency, quality, container, and verification stages.
- `scripts/verify.py` produces the final readiness report.

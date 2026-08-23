# Bootstrap workflow

This is the canonical operating guide for humans and AI assistants. Keep command behavior here synchronized with `scripts/bootstrap.py`.

## Mode contract

| Mode | Purpose | Files or dependencies changed |
| --- | --- | --- |
| `--check` | Compare the repository with the exact configured bootstrap baseline before the first business feature, and run its read-only checks. | No intended project changes. Tools may create disposable caches. |
| `--dry-run` | Execute generator previews and print external commands that would run. | None. |
| `--apply --force` | Generate files, install dependencies, migrate, lint, test, and validate containers in order. | Yes. Requires explicit approval. |

Every mode validates `project.config.toml` once as a preflight. Any failed or unresolved stage stops the workflow immediately.

## First-time sequence

1. Run `scripts/configure_project.py` and confirm `project.config.toml`, including the frontend framework, framework version, and build-tool version.
2. Run `scripts/doctor.py` to inspect required local tools.
3. Run `scripts/bootstrap.py --check`. Missing generated files are expected before first initialization.
4. Run `scripts/bootstrap.py --dry-run` and review every `WOULD-WRITE`, `WOULD-RUN`, and manual gate.
5. Stop. The project owner runs `scripts/approve_config.py` in an interactive terminal, reviews the complete `project.config.toml` printed by the script, and confirms with `y`. The default is rejection. AI assistants must not execute the approval command.
6. Run `scripts/bootstrap.py --apply --force`; it rejects absent approval and any configuration changed after approval.
7. Confirm the automatically executed final verification reports `READY_FOR_FIRST_FEATURE=true`. Until the first feature begins, run `scripts/verify.py` again after bootstrap-related manual changes.

After business development starts, generated manifests, application files and containers belong to the project and are expected to diverge from bootstrap templates. Do not run `bootstrap.py --check` or `verify.py` as project drift gates. Use the installed workflow check, `scripts/verify.sh` and `scripts/verify-delivery.sh` instead. Returning to bootstrap requires an explicit decision to regenerate and review its project-owned outputs; never use `--force` merely to make a mature project match the original skeleton.

## Bootstrap stages

1. Validate project decisions from `project.config.toml`.
2. Create every configured directory and every missing generator-owned file as a syntax-valid, purpose-labelled placeholder. Existing files are never modified by this stage.
3. Replace placeholders with manifests plus frontend, backend, environment, persistence, health-check, and container content.
4. Select Python and synchronize backend and frontend dependencies.
5. Inspect or apply configured persistence migrations.
6. Run enabled lint, type-check, and test gates.
7. Validate container configuration when enabled.
8. Run final contract verification automatically and write a report after apply.

The structure stage derives its file targets from the existing `init_*` generators, so conditional files follow `project.config.toml`: TypeScript versus JavaScript, Alembic, persistence adapters, package managers, Dockerfiles, Nginx, and Compose. It also creates the Git ignore rules, repository guidance, and stable layer documentation. It does not create real `.env` files, lockfiles, dependency directories, caches, logs, runtime data, build output, or reports.

Every placeholder contains `bootstrap-project:placeholder` and a human-readable purpose comment. Strict JSON files use a single `_bootstrap_project_placeholder` property so they remain valid JSON. Content generators may replace only these explicit placeholders unless the user has separately authorized `--force` replacement of human-maintained content.

Do not skip a failed earlier stage and claim a later stage succeeded. Do not use `--force` to replace human-maintained files without reviewing the diff.

## Validation contract

Every `init_* --apply` command must finish by reading back every managed file and printing `VALIDATION: PASSED`. The command must return nonzero when any file is missing or stale.

`scripts/bootstrap.py --apply --force` must finish with `scripts/verify.py`, write `.bootstrap/bootstrap-report.json`, and require `READY_FOR_FIRST_FEATURE=true`. For ordinary later changes, run `scripts/verify.py` without `--report` as the final read-only action.

Approval is stored as the SHA-256 of `project.config.toml` in `.bootstrap/approvals/project-config.sha256`. The approval file is uncommitted runtime state. Any configuration change invalidates it. This approval binds initialization decisions; it does not make bootstrap templates authoritative over later feature code.

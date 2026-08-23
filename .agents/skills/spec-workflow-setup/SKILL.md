---
name: spec-workflow-setup
description: Install, inspect, repair, or verify a project-local OpenSpec workflow with stable AGENTS.md routing and deterministic quality, secret-safety, delivery, and archive scripts. Use when adopting this workflow in a new or existing repository; do not use it to implement a business change.
---

# Spec Workflow Setup

Install the workflow from explicit project configuration. Keep reusable templates in this Skill and generated implementations in the target repository.

Read [references/adoption.md](references/adoption.md) before installing or changing the workflow. It defines the configuration contract, ownership boundary, and supported modes.

## Workflow

1. Inspect the repository, existing `AGENTS.md`, OpenSpec configuration, manifests, Compose files, and current scripts. If `.codegraph/` exists, use CodeGraph before text search for code impact analysis.
2. Run `scripts/install.py --check --project-root <path>`. Treat failures as evidence; do not overwrite files to silence them.
3. If `spec-workflow.config.toml` is missing, run `--init-config`, review every generated value against the real project, and edit it before installation.
4. Initialize OpenSpec and update `openspec/config.yaml` semantically using the actual stack and entrypoints. Do not create a fake PRD path or replace unrelated rules.
5. Run `--dry-run` and report files that would be created, preserved, or blocked.
6. Stop. The user must run `scripts/approve_config.py` in their own interactive terminal. It reviews the two files one at a time through `$PAGER`; each file can be approved or edited individually. Respect `$EDITOR`; if its command is unavailable, stop and show a one-command `EDITOR=vi ...` retry without silently changing editors. Never run the approval command or create/edit its approval file on the user's behalf.
7. After the user reports approval, run `--apply`. Apply must reject missing or stale approval. Existing project scripts are preserved by default. The generated source/change approval entrypoint is installed before requirements or changes are created.
8. Configure the OpenSpec profile and run `openspec update` when the Verify command Skill is missing. This may change user-level OpenSpec configuration; obtain authorization when required.
9. Run `scripts/install.py --check`, then execute the generated `scripts/verify-secrets.sh`, `scripts/verify.sh` and `scripts/verify-delivery.sh` in the project.

## Ownership rules

- `bootstrap-project` owns skeleton creation. This Skill never recreates application structure.
- This Skill owns its templates and the marked `AGENTS.md` routing block.
- Generated `scripts/` entrypoints and `spec-workflow.config.toml` belong to the project after installation.
- `scripts/spec-approval.py` owns durable human approval gates for requirement sources and OpenSpec changes. It pages and approves files one at a time; editing opens only the current file, which must then be reviewed again. AI may run `check-*` but never `approve-*`.
- Never overwrite an existing project script unless the user explicitly requests replacement and `--force` is used.
- Do not keep a second copy of generated script bodies in README files.
- Do not create fake source paths. Every change must cite an approved PRD, bug report, security issue, or technical-debt record.
- `secret-delivery-safety` owns secret-boundary guidance; the generated `scripts/verify-secrets.sh` is the project-owned deterministic gate and must not read untracked real secret files.
- Do not install OpenSpec packages, initialize CodeGraph, create product requirements, or modify business code without explicit scope.
- Never execute `scripts/approve_config.py` or modify `.bootstrap/approvals/`, even when asked to complete every initialization step in one request.
- Never execute generated `approve-source` or `approve-change` commands. Stop and ask the project owner to review and approve in an interactive terminal.

## Completion

Do not report success until installation check passes, OpenSpec can load the repository, required Skills and script entrypoints exist, Shell and Python syntax pass, and baseline quality and delivery checks run successfully or a concrete external prerequisite is reported as blocked.

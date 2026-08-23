<!-- SPEC_WORKFLOW_SETUP_START -->
## Spec workflow

- OpenSpec manages Explore, Propose, Apply, Verify, and Archive for each change.
- Every change must cite an authoritative source such as a PRD, bug report, security issue, or technical-debt record; do not rely on chat history.
- Before Explore or Propose, run `python3 scripts/spec-approval.py check-source <source-path>`; stop when source approval is missing or stale.
- After planning and contracts are final, a human approves the OpenSpec change. Before Apply, Verify, or Archive, run `python3 scripts/spec-approval.py check-change <change-name>`; stop when approval is missing or stale.
- Use `$spec-to-api-contract` for frontend/backend or service boundaries.
- Use `$spec-to-environment-contract` for configuration, proxy, CORS, containers, secrets, persistence, or deployment boundaries.
- Use `$secret-delivery-safety` during setup and whenever an environment contract introduces or changes a sensitive value; real secrets remain outside source, build inputs, images, logs, reports, and browser-visible configuration.
- Use `$tdd-engineering-workflow` for every implementation task.
- After Apply and before Verify, use `$project-documentation` to update only affected durable project documents or explicitly conclude that none are affected.
- Use `$delivery-verification` during Verify.
- Require `./scripts/verify-secrets.sh` through both `./scripts/verify.sh` and `./scripts/verify-delivery.sh <change-name>` before reporting delivery success.
- Require `./scripts/archive-check.sh <change-name>` to pass before Archive.
- When the archive check passes, automatically sync all delta specs before Archive if the merge contains only verified ADDED or unambiguous MODIFIED requirements and has no conflict; do not ask for confirmation in that safe case.
- Stop for human review before spec sync when there is a conflict, any REMOVED requirement, capability retirement, an ambiguous RENAMED requirement, an incomplete task, or incomplete verification.
- Never execute either initialization Skill's `approve_config.py`, any `spec-approval.py approve-*` command, or create/edit `.bootstrap/approvals/`; stop and wait for the user at each human approval gate.
- Do not initialize CodeGraph automatically. When `.codegraph/` exists, use it before text search for code impact analysis.
<!-- SPEC_WORKFLOW_SETUP_END -->

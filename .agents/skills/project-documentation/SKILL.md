---
name: project-documentation
description: Maintain durable project documentation from an approved, implemented OpenSpec change. Use after Apply and before delivery verification to update only affected architecture, development, deployment, operations, API-use, or user-use documentation; also use to conclude explicitly when no long-lived documentation changes are needed.
---

# Project Documentation

Keep long-lived project documentation aligned with the approved change and the implementation that actually passed Apply. This is an incremental maintenance step, not a documentation rewrite.

## Workflow

1. Identify the change name and run the project's change-approval check. Stop if approval is missing or stale.
2. Read `AGENTS.md`, the complete approved change, the current implementation and the existing durable project documents. When `.codegraph/` exists, use it before text search to trace affected code boundaries.
3. Classify documentation impact using [references/impact-routing.md](references/impact-routing.md). Compare the approved external or operational change with existing documentation; do not infer scope from chat history.
4. Update only documents whose maintained subject actually changed. Prefer a focused edit to an existing authoritative document. Create a new durable document only when the project now has a real, otherwise undocumented interface or operational procedure.
5. Cross-check every changed command, path, port, environment variable, API path and topology statement against current project files. Run safe, relevant checks already supported by the project; never execute a destructive deployment command merely because it appears in documentation.
   When sensitive configuration is affected, use `$secret-delivery-safety` and document only variable names, external injection ownership, startup behavior and rotation; never copy values or environment dumps.
6. Return a concise documentation result containing the impact decision, files changed or `none`, evidence checked and any unresolved mismatch. `$delivery-verification` must independently re-check this result and record it in `verification-report.md`.

## Boundaries

- Do not edit PRDs, OpenSpec specs, proposal, design, tasks or contracts to make documentation agree with implementation. A mismatch there is a blocker and returns to the appropriate OpenSpec stage.
- Do not change production code, configuration or scripts to make prose appear correct.
- Do not rewrite unrelated documents, duplicate script bodies, or generate generic README material.
- Do not write `Final status`, approve a change, run the archive gate or archive anything.
- Product requirements describe desired behavior; this Skill maintains documentation for using, developing, deploying and operating the implemented system.

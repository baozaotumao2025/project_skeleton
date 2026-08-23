# Adoption contract

## Design principles

- Keep the OpenSpec lifecycle stable and project implementation replaceable.
- Prefer explicit configuration over stack guessing.
- Generate project-local scripts once; do not make runtime checks depend on the Skill directory.
- Preserve existing files by default. Use a marked block only where safe merging is required.
- Use one entrypoint per concern: specification approval, secret leakage, baseline quality, delivery verification, and archive eligibility.
- Treat OpenSpec structural validation, tests, delivery checks, and human approval as different evidence.

These rules follow the same separation used by established project generators and OpenSpec workflows: generated projects own their output, changes remain focused, verification precedes archive, and archive synchronizes accepted delta specs.

The managed `AGENTS.md` block also owns the archive sync decision. After the local archive gate passes, verified ADDED and unambiguous MODIFIED requirements without conflicts sync automatically. Conflicts, REMOVED requirements, capability retirement, ambiguous RENAMED requirements, incomplete tasks, and incomplete verification remain human review points.

## Project configuration

The installer reads `spec-workflow.config.toml` from the project root. See `assets/spec-workflow.config.example.toml` for the complete schema.

All values are explicit project facts. Commands run through Bash inside their configured working directory. Keep commands non-interactive and deterministic.

## Modes

```bash
python3 <skill>/scripts/install.py --project-root . --init-config
python3 <skill>/scripts/install.py --project-root . --check
python3 <skill>/scripts/install.py --project-root . --dry-run
python3 <skill>/scripts/install.py --project-root . --apply
python3 <skill>/scripts/install.py --project-root . --apply --force
```

- `--init-config` creates the example only when configuration is absent.
- `--check` validates configuration, managed routing, script presence, permissions, and shell syntax.
- `--dry-run` reports intended mutations without writing.
- `--apply` creates missing scripts and installs or updates the marked `AGENTS.md` block.
- `--force` permits replacement of existing entrypoint scripts. Use it only after reviewing the diff and receiving explicit authorization.

The config is an installation input, not a runtime indirection layer. After generation, project scripts are authoritative and may contain project-specific GWT checks that are not represented in config. Never use `--force` casually after such customization.

## Source and change approval

The installer generates `scripts/spec-approval.py` before requirement sources or OpenSpec changes exist. Every change cites an authoritative source: normally a PRD, but a bug report, security issue, or technical-debt record is also valid. The project owner runs `approve-source <path>` after reviewing that source; AI runs `check-source <path>` before Explore and Propose.

After proposal, delta specs, design, tasks, and contracts are final, the project owner runs `approve-change <change-name>`. The approval loop sends each file to `$PAGER` and requires a decision before moving on. Editing opens only the current file in `$EDITOR`, then returns to that file's review. AI and lifecycle automation run `check-change <change-name>` before Apply, Verify, and Archive. Change digests cover all change files except `verification-report.md`; task checkbox state is normalized because Apply legitimately updates completion markers. Adding, deleting, renaming, or otherwise editing planning or contract content invalidates approval.

Approval records are uncommitted under `.bootstrap/approvals/sources/` and `.bootstrap/approvals/changes/`. Keep lifecycle routing in the managed `AGENTS.md` block. Current OpenSpec versions only support operation guidance for Apply and Archive, so configure change checks for those two and do not add ignored operation IDs. Baseline quality checks do not require a product PRD. Delivery and archive entrypoints enforce change approval whenever a change name is supplied.

Before `--apply`, the project owner must run `scripts/approve_config.py` in an interactive terminal. The script reviews both configuration files one at a time through `$PAGER`; each can be approved or edited individually, and empty input rejects. It stores a combined SHA-256 for `spec-workflow.config.toml` and `openspec/config.yaml` in `.bootstrap/approvals/spec-workflow.sha256`. AI assistants must stop at this gate and must not create the approval. Changing either file invalidates it. Dry-run and check do not require approval.

## OpenSpec configuration

The installer does not rewrite arbitrary YAML. Before approval and installation, update `openspec/config.yaml` semantically so it contains the approved PRD routing, actual stack and delivery topology, and all three generated entrypoints. Preserve unrelated schema, artifact rules, and operation guidance.

## Adaptation boundary

| Change | Project-owned file |
|---|---|
| Test, lint, type, build commands | config, then `scripts/verify.sh` |
| Docker topology or health route | config and `scripts/verify-delivery.sh` |
| Contract format | `scripts/check-contracts.sh` and contract Skill |
| Secret classification, examples or injection | `$secret-delivery-safety`, `scripts/verify-secrets.sh`, deployment files and secret documentation |
| Archive eligibility | `scripts/archive-check.sh` |
| Archive spec-sync decision | managed `AGENTS.md` block and Archive Skill |
| Source or change approval policy | `AGENTS.md`, `openspec/config.yaml`, and `scripts/spec-approval.py` |
| Engineering method | corresponding engineering Skill |

Do not add a universal conditional framework for every possible stack. Add a new template only after a second real project needs a materially different shape.

## References

- OpenSpec workflow lifecycle: <https://github.com/Fission-AI/OpenSpec/blob/main/docs/workflows.md>
- OpenSpec change review: <https://github.com/Fission-AI/OpenSpec/blob/main/docs/reviewing-changes.md>
- OpenSpec repository: <https://github.com/Fission-AI/OpenSpec>
- Copier project ownership and update model: <https://copier.readthedocs.io/>

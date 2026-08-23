# Bootstrap troubleshooting

- Missing tool: install or select the configured tool; do not silently substitute another package manager.
- Invalid config: repair `project.config.toml`, then rerun validation before any stage.
- Existing non-placeholder file: stop and request approval before using `--force`.
- Dependency failure: preserve the command output and verify runtime version compatibility.
- Migration failure: verify connection configuration and metadata registration; do not delete migration history.
- Container failure: validate generated files first, then inspect build or health-check output.
- Verification failure: rerun only the failed stage, then rerun the complete verifier.

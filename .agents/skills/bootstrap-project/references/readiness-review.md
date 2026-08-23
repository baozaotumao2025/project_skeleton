# Readiness review prompt

Read the raw output from `scripts/verify.py`. Classify every failed check as blocking or advisory. The repository is ready for feature development only when all blocking checks pass.

Do not override a failed command with subjective judgment. Report the exact failed stage, the evidence, and the smallest corrective action. Keep optional improvements separate from blockers.

# Project decision prompt

Use this prompt only when the user asks for help choosing overrides. Normal configuration creation must use the interactive TUI or versioned defaults through `scripts/configure_project.py` and must not require an AI interview.

Show both the versioned default and versioned recommended value for every requested decision. Ask only which values the user wants to override. Express every override as a deterministic `--set section.key=value` argument.

Keep adapter and migration-tool values open to project-specific lowercase identifiers when the user overrides them. Never duplicate the API prefix under frontend and backend; use the single `api.prefix` value.

Prefer invoking the configuration script over writing TOML with model-generated text. Do not choose a version merely because it is newest; change pinned defaults only through an explicit skill revision.

When a configuration already exists, preserve it as the current state. Explain that existing values override versioned defaults. Never reset to defaults unless the user chooses reset in the TUI or passes `--reset-defaults` explicitly.

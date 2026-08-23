# Environment contract prompt

Produce a table with: variable name, owner (`frontend` or `backend`), required, sensitive, safe example, validation rule, and purpose.

Rules:

- Frontend variables are public at build or runtime. Never place server secrets in them.
- Backend secrets must have no real value in `.env.example`.
- Keep database and external-service endpoints configurable.
- Separate environment identity, logging level, API origin, CORS origins, persistence connection, and security material.
- Generate `.env.example` files from the contract; do not copy real `.env` contents.

## Generated variables

| Variable | Owner | Sensitive | Purpose |
| --- | --- | --- | --- |
| `VITE_API_BASE_URL` | frontend | no | Browser-visible backend origin; the shared API prefix remains in `project.config.toml`. |
| `APP_ENV` | backend | no | Runtime environment identity. |
| `HOST` / `PORT` | backend | no | Backend bind address and port. |
| `LOG_LEVEL` | backend | no | Backend logging threshold. |
| `CORS_ORIGINS` | backend | no | Comma-separated allowed browser origins. |
| `PERSISTENCE_ADAPTER` | backend | no | Selected persistence product or adapter. |
| `PERSISTENCE_PROVISIONING` | backend | no | `embedded`, `compose`, `external`, or `none`; controls where persistence is provided. |
| `DATABASE_URL` | backend | potentially | Adapter-specific connection URL; leave empty in `.env.example` when no safe generic value exists. |

Do not duplicate `api.prefix` as frontend and backend environment variables. Generate a safe SQLite example only when the selected adapter is SQLite; otherwise leave the connection URL unset for the project owner.

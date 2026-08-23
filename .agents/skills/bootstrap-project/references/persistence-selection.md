# Persistence selection prompt

Do not assume a database or default adapter. First determine whether the project needs relational data, document data, key-value data, object/file storage, another persistence category, or no persistent store. Then compare only compatible adapters and return: category, selected adapter, access mode, driver, migration approach, local development setup, container setup, test isolation strategy, and affected files.

Keep `services -> repositories -> db/models` stable. A persistence change may replace repository, model, database, environment, and migration implementations, but must not force transport-specific objects into services or domain code.

Treat `backend/data/` as technology-neutral local persistent runtime data, not as a directory owned by one database product.

## Provisioning decision

Select `persistence.provisioning` independently from the adapter:

- `embedded`: persistence runs with the application, such as SQLite.
- `compose`: this repository provides a local database service in Compose.
- `external`: infrastructure outside this repository provides persistence.
- `none`: persistence is disabled and the adapter, mode, and migration tool must also use their no-persistence values.

Use `embedded` for SQLite. Do not infer `compose` merely from a database product name.

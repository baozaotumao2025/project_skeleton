# Secret contract and delivery gates

## Environment contract fields

For every environment value record:

- `name`
- `consumer`: frontend, backend, or infrastructure
- `lifecycle`: build-time or runtime
- `required`
- `sensitive`
- `source`
- `safe_example`
- `validation`
- `purpose`
- `failure`

For `sensitive: true`, require a backend or infrastructure runtime consumer, an external uncommitted file or secret manager source, an empty safe example, and fail-closed behavior when required. Forbid frontend consumers, `VITE_*`, Docker build arguments, Dockerfile values, repository files and image defaults.

## Project-owned files

Committed files may include:

- `.env.example` and service-specific `.env.example` files with safe values;
- `deploy/backend.env.example` containing only declared names and safe examples;
- a production Compose definition that refers to an external file path or platform-managed secret;
- `.gitignore` rules covering local environment files, private keys and secret directories;
- `scripts/verify-secrets.sh` as the deterministic entrypoint;
- deployment and secret-management documentation.

Do not generate a populated injection file. The operator creates it outside the checkout, normally under `/etc/<application>/`, with owner-only permissions. Avoid speculative secret names: examples follow actual settings or an approved environment contract.

## Deterministic checks

The project entrypoint should fail on:

1. tracked `.env`, private-key or secret-directory files, except explicit examples;
2. known credential signatures in tracked text;
3. sensitive `VITE_*` names in executable configuration or frontend source;
4. sensitive Dockerfile `ARG` or `ENV` declarations;
5. non-empty sensitive assignments in committed environment examples;
6. credential signatures in frontend production output;
7. credential signatures or sensitive defaults in named Docker image configuration and history.

Never echo matching content. Optional tools such as Gitleaks or Trivy may add coverage, but their absence must not silently disable the built-in gate. When policy requires an external scanner, fail with an installation prerequisite rather than claiming PASS.

Use a disposable probe to test a new sensitive path. Verify the backend receives it at runtime, it is absent from frontend assets and image metadata, and missing required configuration fails as designed. Destroy the test container and probe after verification.

## Production injection

Build and publish images without secret values. At deployment, inject a backend runtime file or platform secret:

```bash
BACKEND_ENV_FILE=/etc/<application>/backend.env \
docker compose -f deploy/compose.production.yaml up --detach
```

The committed Compose file may expose the path variable but must not contain the file contents. Do not use environment-dumping commands as health checks. Test configuration presence through application startup or a redacted assertion.

## Rotation and incidents

Normal rotation updates the external source, recreates the backend container, verifies service health, then revokes the old credential. A suspected leak requires immediate revocation, provider audit, history and image cleanup, cache invalidation, replacement deployment, and an incident record. Removing a value only from the latest source revision is insufficient.

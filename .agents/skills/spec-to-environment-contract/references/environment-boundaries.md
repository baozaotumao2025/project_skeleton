# Environment boundaries

Classify configuration before naming it:

| Class | Available to | Secret allowed |
|---|---|---|
| Browser-visible | downloaded client code | No |
| Build-time | build process and possibly its output | No; use backend/infrastructure runtime injection instead |
| Application runtime | server process | Yes, through the project's secret mechanism |
| Infrastructure runtime | proxy, scheduler, container platform | Yes, with least exposure |

Prefer same-origin browser requests with an edge proxy when the production topology supports it. Then the browser uses a relative public route while infrastructure resolves the internal service address. Use CORS only for intentional cross-origin access; define exact allowed origins, methods, headers, and credential behavior rather than a permissive wildcard.

When a detected frontend tool exposes specially prefixed variables to browser bundles, treat every such variable as public. When an edge proxy, container orchestrator, health check, or persistent volume exists, document the public route, internal service address, readiness dependency, configuration override source, and data ownership. Do not introduce these components when the project does not use them.

For each environment value record: name, owner/consumer, lifecycle, required/default behavior, sensitivity, safe example, validation, source/injection mechanism, purpose, and environments where it applies. Verify the name against code or infrastructure that actually reads it and reject values with no consumer.

When any value is sensitive, use `$secret-delivery-safety` before approval. Its project-local gate must reject browser-prefixed names, build arguments, image defaults, committed real environment files and non-empty sensitive examples.

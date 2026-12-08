# DECISIONS

Use a monorepo for synchronized changes and one Python image across the API, migrations, worker and scheduler. Redis handles transient broker and result data. PostgreSQL handles durable domain data. The same-origin status endpoint keeps Docker DNS internal. Reserve future modules with directory documentation.

- Use loopback bindings with an internal storage network to match the single-owner development scope.
- Make the migration a separate start step so an application startup cannot implicitly change the schema.
- Keep app source bind mounts read-only in runtime containers. The separate development shell owns workspace editing.
- Use Playwright with the matching Chromium headless shell and keep its image behind the testing profile.
- Reserve embeddings and sandbox image contexts until their runtime contracts exist. The voice profile reports its deferred status explicitly.
- Use a PostgreSQL singleton constraint and serialized setup transaction. The bootstrap secret authorizes setup and the stored owner closes it.
- Keep authentication in the API and the opaque cookie on the frontend origin. PostgreSQL holds token digests and Redis holds attempt counters. Use a separate Compose project with isolated storage for mutable tests and restore verification.

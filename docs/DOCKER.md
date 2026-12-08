# DOCKER

Compose uses service DNS on a private bridge. Web and API publish loopback ports. Development adds source binds and named caches. The production template uses built application images for local use. Ollama is opt-in. Embedding, voice and sandbox directories reserve future build contexts.

Normal stop, restart and rebuild preserve named volumes. Deleting volumes destroys the corresponding database, Redis, models or developer state.

| Service | Network | Persistent state |
| --- | --- | --- |
| web | default | Development dependencies |
| api | default and storage | Database through SQLAlchemy |
| db | storage | PostgreSQL data |
| redis | storage | Redis append-only data |
| worker and scheduler | storage | Broker and verification results through Redis |
| dev | default | Claude settings, uv cache and pnpm store |

The storage network is internal. The dev container uses the API through service DNS. Backup and migration scripts use dedicated Docker commands to reach storage services. The testing profile starts a Playwright runner on the default network.

To validate the local production template, run `docker compose -f compose.yaml -f compose.prod.yaml config --quiet` after bootstrap has produced `.env`. Use the same file arguments with `up -d --wait db redis`, `run --rm api alembic upgrade head`, then `up -d --build --wait` for a local production-mode run. Stop the development stack first.

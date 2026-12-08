# DEVELOPMENT

Run `./scripts/bootstrap.ps1` in PowerShell with Docker Desktop in Linux container mode. Enter the development container with `docker exec -it alter-dev bash` or use VS Code Reopen in Container. Run `./scripts/test.ps1` and `./scripts/lint.ps1` before submitting changes.

When direct registry downloads time out but Docker Desktop has reachable proxies configured, run `./scripts/bootstrap.ps1 -UseDockerProxy` and `./scripts/test.ps1 -UseDockerProxy`. The scripts pass both proxy addresses as build arguments.

The developer image installs a pinned Claude Code release through Anthropic's npm package. The `claude` volume persists configuration. Authenticate from the developer shell if needed. [Claude Code installation reference](https://github.com/anthropics/claude-code/blob/main/README.md)

Run `./scripts/logs.ps1 -Follow -Service api,web` to inspect logs. Run `./scripts/migrate.ps1` to apply new migrations. Source changes under the mounted API and web directories reload automatically. Rebuild with bootstrap after changing dependencies, TypeScript or Next.js configuration, or Dockerfiles.

Run `./scripts/backup.ps1` to create a custom-format dump under `data/backups`. Run `./scripts/restore.ps1 -Path <dump>` and type `RESTORE` to replace the database objects represented in the dump. The script uses transactional restore and pauses application services. Treat dumps as private data.

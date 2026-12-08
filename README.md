# ALTER

The Ruthless Self. A local-first personal AI alter ego for one owner.

Phase 1 adds first-run owner setup, sign-in, a protected dashboard, profile, settings, session controls and an audit trail to the Docker foundation.

## Start

Use Docker Desktop in Linux container mode and run from PowerShell.

```powershell
./scripts/bootstrap.ps1
```

- Dashboard at http://127.0.0.1:3000
- API docs at http://127.0.0.1:8000/docs
- Readiness at http://127.0.0.1:8000/ready

Run `./scripts/test.ps1`, `./scripts/lint.ps1` and `./scripts/stop.ps1` from the project directory.

Use `-UseDockerProxy` with bootstrap or tests when Docker Desktop requires its configured proxy. Tests start a separate Compose project with disposable PostgreSQL and Redis. Pass `-VerifyRestore` to also check migration downgrade and upgrade and restore a backup in the test project.

At first run, read `ALTER_BOOTSTRAP_SECRET` from the ignored local `.env` and use it on the setup page. [Owner setup and recovery](docs/AUTHENTICATION.md)

See [architecture](docs/ARCHITECTURE.md), [development](docs/DEVELOPMENT.md), [progress](docs/PROGRESS.md) and [roadmap](docs/ROADMAP.md).

# Owner authentication

Start Docker Desktop in Linux mode and run `./scripts/bootstrap.ps1 -UseDockerProxy` when the local Docker proxy is required. Open http://127.0.0.1:3000. The dashboard redirects to setup on an empty database, then to sign-in once the owner exists.

Read the `ALTER_BOOTSTRAP_SECRET` entry in the ignored local `.env` file as the local operator. Paste its value into the setup form and choose a username, display name, optional email and matching password. Keep the value out of terminal transcripts and shared logs. The bootstrap script adds the secret to an existing environment file if needed. Setup closes after the first successful transaction.

Usernames are normalized to lowercase and use 3–32 letters, digits or the allowed punctuation `_.-`. Passwords require 12–128 characters and accept spaces, pasted values and password managers. Authentication uses Argon2id. Configure memory in KiB, iterations and parallelism with `ALTER_ARGON_MEMORY`, `ALTER_ARGON_TIME` and `ALTER_ARGON_PARALLELISM`. Successful sign-in upgrades hashes when the configured policy changes. Redis tracks separate limits for setup, sign-in and password verification using `ALTER_LOGIN_ATTEMPTS` and `ALTER_RATE_SECONDS`.

To recover a lost password, run the following in an interactive operator terminal with the local Docker project running.

```powershell
docker compose -f compose.yaml -f compose.dev.yaml exec api python -m app.security.recovery
```

The command prompts for matching passwords without echo, preserves profile and settings, revokes sessions, and writes a recovery event. Database, host and Docker operator access remain privileged.


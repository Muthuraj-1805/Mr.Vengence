# Phase 1 report

Phase 1 is complete. The local development stack is running and is ready for the owner to complete first-run setup.

## Baseline

All seven Phase 0 services were running. API, web, PostgreSQL, Redis, worker and scheduler were healthy. Alembic reported `0001_pgvector`, PostgreSQL reported pgvector 0.8.1, Redis returned PONG and the developer container reported Claude Code 2.1.336. The existing Docker scripts passed five pytest cases, three Vitest cases, one Playwright case, Ruff, ESLint, TypeScript and Prettier.

## Implementation checklist

- [x] Review the repository and verify the Phase 0 baseline.
- [x] Add transactional owner storage and migration.
- [x] Add setup, authentication, sessions, recovery, profile, settings and audit APIs.
- [x] Implement protected navigation, dashboard, security centre and activity.
- [x] Verify migration cycles and backup restoration in isolated infrastructure.
- [x] Run tests and lint, confirm live health and update documentation.

Use a database constraint for the single-owner invariant. Store opaque session token digests in PostgreSQL and apply absolute and idle expiration. Require an exact browser origin and a session-bound CSRF value for authenticated mutations. Keep public monitoring on the existing system endpoints and send credentials only through the same-origin application gateway.

## Implementation

| Location | Changes |
| --- | --- |
| `backend/app/models/owner.py` and `backend/migrations/versions/0002_owner_auth.py` | Five PostgreSQL tables and indexed session and audit timestamps |
| `backend/app/api/v1/owner.py`, `backend/app/schemas/owner.py`, `backend/app/security/` | Owner API, validation, Argon2id, session and CSRF enforcement, audit retention and interactive recovery |
| `backend/app/{config,main}.py`, `backend/app/api/v1/system.py`, `backend/migrations/env.py` | Environment setup, security headers, redacted validation and phase reporting |
| `apps/web/app/(owner)/`, `app/setup/`, `app/login/`, `app/api/owner/` | Protected workspace, entry routes and fixed-route server proxy |
| `apps/web/components/shared/` and `lib/owner-api.ts` | Forms, session controls, preferences, activity and a server-side authentication guard |
| `compose.test.yaml`, `scripts/test.ps1`, `scripts/verify_restore.sh` | Disposable PostgreSQL and Redis test project, migration-cycle checks and backup verification |
| `backend/tests/`, `apps/web/tests/`, `tests/e2e/` | Regression and owner-flow tests |
| `compose.yaml`, `.env.example`, `scripts/bootstrap.ps1`, `backend/{pyproject.toml,uv.lock}` | Bootstrap secret, scoped configuration and pinned Argon2id dependency |

The five database models are `owners`, `owner_profiles`, `auth_sessions`, `application_settings` and `audit_logs`. The Phase 1 revision follows `0001_pgvector`. See the endpoint inventory and setup and recovery instructions. [API](API.md) · [Authentication](AUTHENTICATION.md) · [Sessions](SESSION_MANAGEMENT.md)

```text
backend/app/
  api/v1/owner.py
  models/owner.py
  schemas/owner.py
  security/{audit,credentials,recovery}.py
backend/migrations/versions/0002_owner_auth.py
backend/tests/security/test_owner.py
apps/web/
  app/(owner)/{layout,page}.tsx
  app/(owner)/{activity,identity,security,settings}/page.tsx
  app/(owner)/security/sessions/page.tsx
  app/{login,setup}/page.tsx
  app/api/owner/[...path]/route.ts
  components/shared/{auth-form,owner-workspace}.tsx
  lib/owner-api.ts
  tests/owner.test.tsx
tests/e2e/dashboard.spec.ts
compose.test.yaml
scripts/verify_restore.sh
docs/{AUTHENTICATION,SESSION_MANAGEMENT,PHASE_1_REPORT}.md
docs/phase1-setup.png
```

Modified foundation files also include the root layout and stylesheet, Next.js and Playwright configuration, backend unit tests and the isolated lint command. Updated project guides include `README.md`, `CLAUDE.md`, and the architecture, security, database, API, roadmap, decisions and progress documents.

## Docker, migration and restoration

The standard development bootstrap built and started the seven services. PostgreSQL persisted `0002_owner_auth` and pgvector 0.8.1, and Redis retained a temporary key across a restart. The API and dashboard publish loopback ports 8000 and 3000. PostgreSQL and Redis remain on the internal storage network. The primary setup status was still open after verification.

The isolated Compose project uses a unique project name, random credentials and tmpfs storage for PostgreSQL and Redis. Alembic upgraded, downgraded to `0001_pgvector`, upgraded again and reported no pending schema operations. The browser tests created representative records. The verification script created a custom-format dump, restored it into a separate database in the test cluster, and checked the revision, extension version, updated owner name, profile and settings, session table and password-change audit event. The disposable databases, containers, networks and runner image were removed after verification.

## Commands

```powershell
./scripts/bootstrap.ps1 -UseDockerProxy
./scripts/test.ps1 -UseDockerProxy -VerifyRestore
./scripts/lint.ps1
```

Dependency locking used `uv lock` in the Python image. Verification also included the standalone Next.js production build, live readiness and setup status probes, and a primary PostgreSQL and Redis restart. The original local database received the additive upgrade only. The destructive restore wrapper remains an explicit operator action.

## Final verification results

| Check | Result |
| --- | --- |
| pytest | 22 passed, including concurrent setup, insecure origins, CSRF, password and token storage, rate limiting, absolute and idle expiry, revocation, recovery, preferences and audit redaction |
| Vitest | 7 passed across three files |
| Playwright | 2 passed, including first-run setup, credentials, protected navigation, profile and settings persistence, password change, session revocation and live dashboard status |
| Static checks | Ruff, ESLint, TypeScript route generation and type checking, and Prettier passed |
| Isolated restore | Passed after the final test run, including migration and extension checks and representative data |

The recovery test simulated the interactive password prompt and verified the real database update, session revocation and audit event. Pytest reported one upstream Starlette/AnyIO deprecation warning. The browser revocation assertion checks the revoked session directly to avoid racing against browser redirection.

## Startup and setup

Open [ALTER](http://127.0.0.1:3000). Retrieve the `ALTER_BOOTSTRAP_SECRET` value from the ignored local `.env` and enter it with your chosen credentials. Setup closes after the first owner is created. [Authentication and recovery](AUTHENTICATION.md)

![Phase 1 first-run setup screen with empty fields](phase1-setup.png)

## Assumptions and next phase

The stack assumes a trusted local host and operator. Production-mode browser sign-in requires HTTPS termination and an exact configured origin. Database operators have write access to the audit store. Phase 2 is character and digital identity.

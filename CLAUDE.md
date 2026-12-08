# ALTER development instructions

ALTER is a local-first personal AI alter ego for one owner. Read docs/ARCHITECTURE.md, docs/ROADMAP.md and docs/PROGRESS.md before changing scope.

- Keep work within the current phase's acceptance criteria. Preserve future module boundaries until their phase starts.
- Work through Docker. Install dependencies and run builds, migrations, lint and tests in containers. Use PowerShell for Docker orchestration on Windows.
- Keep web UI and the same-origin status gateway in apps/web. Keep HTTP contracts and domain boundaries in backend/app, schema revisions in backend/migrations and infrastructure in compose and docker directories.
- Prefer typed code and clear service boundaries. Validate external input at boundaries. Pin dependencies and update uv.lock or pnpm-lock.yaml with the appropriate package manager.
- Use Alembic for schema changes, verify pgvector and use timezone-aware timestamps. Document destructive migration behavior.
- Keep credentials out of Git, images, logs and fixtures. Use scoped runtime settings and loopback ports. Give future agents deny-by-default permissions and require approval for high-risk execution.
- Preserve the ruthless strategist voice, evidence-based accountability, respect for genuine limitations and owner control of roast intensity. Keep permissions independent from personality.
- Verify changed behavior through its normal entry point, run containerized tests and lint, and record results and limitations. Claim only implemented and verified behavior.
- Update docs/PROGRESS.md after each completed task and update architecture or decisions when interfaces change.
- Run owner and browser tests through the isolated Compose test project. Exercise downgrade and restore against disposable PostgreSQL only. Require backend authorization and CSRF on protected mutations.

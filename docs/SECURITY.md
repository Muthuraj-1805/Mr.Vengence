# SECURITY

Bootstrap generates local secrets into ignored `.env`. Runtime services receive scoped variables. Application containers are unprivileged and have no Docker socket. PostgreSQL and Redis have no published ports. Phase 1 uses a single bootstrap-authorized owner, Argon2id, server-managed sessions, exact origin and CSRF checks, and Redis attempt limits. Logs omit credentials, request bodies and exception details. Future execution requires scoped permissions, approvals, auditing and emergency stop.

## Trust boundaries

- Browser requests reach the frontend through loopback. The owner gateway forwards a fixed set of API routes and selected headers over Compose DNS. The status gateway retains the Phase 0 system endpoints.
- The API crosses from the application network to the internal storage network. Workers and the scheduler stay on the storage network.
- The development shell can edit the repository bind mount. Runtime hot reload mounts are read-only. The developer tools are available to the owner through the development container.
- Health responses contain service readiness and build metadata. Application failure events use fixed event names in JSON logs.

Future external tools will enforce grants at execution and record the decision independently of model output. Provider adapters will receive their own credentials and data limits. See [autonomy](AUTONOMY.md) for approval and emergency-stop boundaries.

The supplied stack assumes a trusted local host and Docker operator. HTTPS deployments require a trusted TLS terminator and matching origin configuration. The stack has no MFA or network perimeter monitoring. Audit storage is application-append-only and remains mutable to database operators. [Authentication](AUTHENTICATION.md) · [Session management](SESSION_MANAGEMENT.md)

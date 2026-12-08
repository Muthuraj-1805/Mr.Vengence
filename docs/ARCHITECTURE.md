# ARCHITECTURE

Next.js serves a same-origin status endpoint that calls FastAPI by Compose service DNS. FastAPI owns configuration and readiness. SQLAlchemy handles PostgreSQL access and Alembic owns schema changes. Redis serves as the Celery broker and result backend. The worker handles an infrastructure verification task. Beat has an empty schedule.

Future domain modules own their policies and data access through repositories. API routes validate inputs and delegate to services. The intelligence layer will define provider-neutral request, response and capability contracts for Claude, OpenAI and Ollama adapters.

```mermaid
flowchart LR
    Browser --> Web["Next.js dashboard"]
    Web --> API["FastAPI"]
    API --> DB["PostgreSQL + pgvector"]
    API --> Redis
    Redis <--> Worker["Celery worker"]
    Beat["Celery Beat"] --> Redis
```

| Boundary | Ownership |
| --- | --- |
| Identity and character | Owner profile, personality versions and delivery controls |
| Memory and knowledge | Provenance, ingestion, retrieval, retention and owner corrections |
| Goals, tasks and discipline | Commitments, execution records and evidence-backed review |
| Reflection | Review history and proposals for owner approval |
| Intelligence and providers | Model capabilities, routing and privacy-aware provider adapters |
| Agents, tools, autonomy and security | Planning, permission decisions, execution and audit events |
| Integrations and voice | Explicitly configured external adapters |
| Shared packages | Cross-application contracts and tooling configuration when needed |

Phase 1 adds a same-origin owner gateway alongside the status endpoint. FastAPI manages owner setup, session verification, preferences and audit writes. PostgreSQL owns the single-owner invariant and session state. Redis tracks authentication attempt limits and continues to serve Celery. Protected Next.js pages verify access with FastAPI before rendering. The dashboard obtains worker availability from Celery and API uptime from the process clock.

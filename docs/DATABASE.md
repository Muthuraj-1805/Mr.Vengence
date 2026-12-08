# DATABASE

Alembic enables pgvector and readiness verifies it. Future timestamps use `timestamptz` and UTC. Proposed entities include identity, personality revisions, conversations and messages, memories and embeddings, goals, tasks, commitments, failures, discipline scores, reflections, agents, permission grants, approvals, audit events and integrations.

The owner is the root of authorization. Personality revisions belong to the owner and can be referenced from conversations and evaluations. Memories carry source references, timestamps and retention state. Embedding rows should record the provider, model and vector dimensions. Tasks can belong to goals and commitments. Failures, scores and reflections should reference the evidence used to derive them. Tool executions should reference the actor, permission decision, approval and corresponding audit event.

The first migration manages the extension and Alembic revision only. Its downgrade preserves the extension to protect dependent data. Redis state is transient application infrastructure and is outside the PostgreSQL dump.

Revision `0002_owner_auth` adds UUID-backed owners, profiles, settings, authentication sessions and audit events. The singleton key enforces one owner. Profiles and settings use validated JSONB fields and owner foreign keys. Session token digests are unique. Session expiry and audit timestamps are indexed. Downgrade drops the five Phase 1 tables and applies only to disposable test infrastructure during verification.

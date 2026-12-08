# MEMORY

Plan owner-scoped capture, provenance, retrieval, correction, export and deletion. Use PostgreSQL for durable storage and introduce vector retrieval after embedding and privacy contracts.

Capture should retain the source, collection time and owner scope. Retrieval should apply authorization and retention filters before ranking results. Corrections and deletion must propagate to derived embeddings and indexes. Store the embedding model and dimensions with each derived vector so model changes can be migrated explicitly.

Phase 0 provides the database extension and a readiness probe. The memory and knowledge modules are reserved for Phase 3.

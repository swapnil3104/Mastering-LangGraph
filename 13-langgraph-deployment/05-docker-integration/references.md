# References — Docker Integration

> Module: **13 — LangGraph Deployment** | Lesson: **05**

## Official Documentation

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server) — `langgraph up`, `langgraph build`, and `langgraph dockerfile` usage.
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — PostgreSQL checkpointer and semantic `pgvector` store requirements.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Runtime requirements for serving graphs.
- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Deploying built containers in Cloud, Hybrid, or Self-Hosted topologies.
- [LangChain Academy](https://academy.langchain.com/) — Deployment walkthroughs with Docker and Compose.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Server runtime configuration reference.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — CLI source code and container integration details.

## Current (`>=1.0.0`) vs. Deprecated Terminology & APIs

| Current (`>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `image_distro: "wolfi"` (or `"bookworm"`) | Unpinned legacy Debian base images | Smaller footprint, fewer CVEs, faster pulls. |
| `langgraph dockerfile` + `langgraph build` | Hand-maintained forks of server Dockerfile | Stays aligned with upstream Agent Server releases. |
| `pgvector/pgvector:pg16` with `service_healthy` | Plain `depends_on` without healthchecks | Eliminates boot race conditions and enables vector store search. |
| Runtime `env_file` / secret-manager injection | Baking `.env` into image layers | Required for container security hygiene. |

# References — Environment Configuration

> Module: **13 — LangGraph Deployment** | Lesson: **06**

## Official Documentation

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server) — Loading `.env` files via `langgraph.json` in `dev` and `up`.
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Current `LANGSMITH_*` tracing environment variables.
- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Encrypted environment variables in **LangSmith Deployment**.
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — `POSTGRES_URI` and connection pooling considerations.
- [LangChain Academy](https://academy.langchain.com/) — Production deployment best practices.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Server runtime configuration reference.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and environment handling.

## Current (`>=1.0.0`) vs. Deprecated Environment Variables

| Current (`>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `LANGSMITH_TRACING=true` | `LANGCHAIN_TRACING_V2=true` | Preferred tracing toggle. |
| `LANGSMITH_API_KEY` | `LANGCHAIN_API_KEY` | Preferred API key for LangSmith & deployments. |
| `LANGSMITH_PROJECT` | `LANGCHAIN_PROJECT` | Isolates traces by service & tier. |
| `LANGSMITH_ENDPOINT` | `LANGCHAIN_ENDPOINT` | Supports EU/self-hosted LangSmith URLs. |
| Runtime-injected secret manager vars | `load_dotenv(override=True)` in graph modules | Avoids stale file overrides in production. |

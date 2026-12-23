# References — LangGraph API

> Module: **13 — LangGraph Deployment** | Lesson: **02**

## Official Documentation

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server) — Accessing `/docs`, `/info`, and streaming endpoints on a running server.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Streaming modes and execution concepts underlying the API.
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Thread state and checkpoint history semantics surfaced over REST.
- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Managed API hosting, authentication, and Studio integration.
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Tracing API runs end to end.
- [LangChain Academy](https://academy.langchain.com/) — Tutorials covering SDK usage and streaming clients.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Core graph and streaming type reference.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, SDK contracts, and release notes.

## Current (`>=1.0.0`) vs. Deprecated Terminology & APIs

| Current (`>=1.0.0` / `langgraph-sdk`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `langgraph_sdk.get_client()` / `get_sync_client()` | Ad-hoc `requests` wrappers around internal routes | Typed async/sync clients with SSE framing built in. |
| `stream_mode="messages-tuple"` / `["updates", "custom"]` | Single-mode legacy event polling | Supports multiplexed SSE frames on one HTTP stream. |
| `langgraph_sdk.Auth` (`auth.path` in `langgraph.json`) | Custom reverse-proxy-only auth hacks | Resource-level `@auth.on.<resource>.<action>` filtering. |
| `GET /ok` & `GET /info` | Custom `/ping` endpoints | Standard readiness and capability discovery routes. |
| `http.app` for custom routes | Forking API server internals | Mount webhooks/health extras cleanly alongside Agent Protocol. |

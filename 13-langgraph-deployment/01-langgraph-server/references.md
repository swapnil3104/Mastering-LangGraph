# References — LangGraph Server

> Module: **13 — LangGraph Deployment** | Lesson: **01**

## Official Documentation

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server) — Setup for `langgraph.json`, `langgraph dev`, and Studio connection.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Core runtime, StateGraph, and deployment concepts.
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointer and Store semantics used by LangGraph Server.
- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Managed **LangSmith Deployment** (Cloud / Hybrid / Self-hosted) and LangSmith Studio.
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Tracing and monitoring served graphs.
- [LangChain Academy](https://academy.langchain.com/) — Guided courses covering graph authoring and deployment.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Official Python class and method reference.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, issues, and release notes.

## Current (`>=1.0.0`) vs. Deprecated Terminology & APIs

| Current (`>=1.0.0` / LangSmith Deployment) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| **LangSmith Deployment** / **LangSmith Agent Server** | *LangGraph Cloud* / *LangGraph Platform* | Rebranded under LangSmith; same `langgraph.json` and `langgraph-cli` workflow. |
| `langgraph dev` (in-memory hot reload) | Early custom `uvicorn` scripts for Studio | Preferred zero-Docker local server with built-in Studio link. |
| `langgraph.json` with `image_distro` (`"debian"`, `"bookworm"`, `"wolfi"`) | Ad-hoc custom base Dockerfiles without CLI | Use `dockerfile_lines` only for minimal OS packages on top of the managed base. |
| `builder.compile()` (runtime-injected persistence) | Passing `MemorySaver()` inside server graphs | Server injects durable Postgres/local persistence automatically. |
| `auth.path` (`langgraph_sdk.Auth`) & `http.app` | Forking server internals | Supported extension hooks in `langgraph.json`. |

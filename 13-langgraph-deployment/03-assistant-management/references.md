# References — Assistant Management

> Module: **13 — LangGraph Deployment** | Lesson: **03**

## Official Documentation

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server) — Managing default and custom assistants locally.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Graphs, runtime context, and configuration fundamentals.
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — How assistant configuration interacts with persisted threads and store memory.
- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Managing assistants and versions in **LangSmith Deployment** and Studio.
- [LangChain Academy](https://academy.langchain.com/) — Guided courses on deploying and configuring multi-persona agents.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `StateGraph`, `context_schema`, and `Runtime` reference.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and SDK definitions.

## Current (`>=1.0.0`) vs. Deprecated Terminology & APIs

| Current (`>=1.0.0` / `langgraph-sdk`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `context_schema` + `Runtime[Context]` | Untyped `config["configurable"]` dicts only | Provides typed, validated runtime context alongside legacy `config`. |
| Immutable `assistant_versions` + `set_latest()` | Overwriting prompt configs in place | Enables instant rollback and full audit history. |
| `if_exists="do_nothing"` with deterministic UUID | Manual duplicate checks before `create()` | Idempotent seeding in CI/CD pipelines. |
| `client.assistants.get_schemas()` | Hardcoded duplicate JSON schemas in frontends | Single source of truth generated from graph types. |

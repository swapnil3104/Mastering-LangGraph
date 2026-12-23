# References — Understanding the Ecosystem

Curated official references spanning **LangChain**, **LangGraph**, and **LangSmith**, plus current v1.0 API guidance.

## Official Ecosystem Documentation

- [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Orchestration runtime and durable execution concepts.
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart) — Getting started with agents and graphs.
- [LangGraph Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — `StateGraph`, `MessagesState`, reducers, and conditional routing.
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Thread-scoped checkpointing (`InMemorySaver`) and cross-thread stores.
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Tracing, monitoring, latency/cost tracking, and evaluations.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Official API docs for LangGraph classes and modules.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, examples, and release notes.
- [LangChain Docs Hub](https://docs.langchain.com) — Unified entry point for LangChain, LangGraph, and LangSmith.
- [LangChain Academy](https://academy.langchain.com/) — Guided courses on stateful agents and observability.

## Internal Lesson Guides

- [langchain-overview.md](./langchain-overview.md)
- [langgraph-overview.md](./langgraph-overview.md)
- [langsmith-overview.md](./langsmith-overview.md)
- [ecosystem-comparison.md](./ecosystem-comparison.md)

## Current (`langgraph>=1.0.0`) vs Deprecated APIs

| Use This (Current v1.0) | Avoid This (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | Canonical high-level agent factory in v1.0 |
| `from langgraph.graph import StateGraph, START, END, MessagesState` | `MessageGraph` | Use `StateGraph(MessagesState)` for chat histories |
| `StateGraph(State, input_schema=..., output_schema=..., context_schema=...)` | `config_schema` | `context_schema` types immutable runtime context |
| `from langgraph.checkpoint.memory import InMemorySaver` | Older `MemorySaver` alias (prefer `InMemorySaver`) | Current standard in-memory checkpointer |
| `LANGSMITH_TRACING=true` | Legacy `LANGCHAIN_TRACING_V2=true` | Preferred environment variable name for LangSmith tracing |

# References — Introduction to LangGraph

Curated official documentation, architecture references, and API version guidance for `01-introduction-to-langgraph`.

## Official LangGraph Documentation (`langgraph>=1.0.0`)

- [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level philosophy, durable execution, and core capabilities.
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart) — First agent and graph setup walkthrough.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — State, reducers, nodes, edges, `Command`, and `Send`.
- [Using the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Practical patterns for schemas, routing, and compilation.
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointers (`InMemorySaver`), threads, replay, and stores.
- [LangGraph Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts) — Pausing execution for human review and resuming via `Command(resume=...)`.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Module-level class and method reference.

## Foundational Research & Source Repositories

- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, release notes, and issue tracker.
- [LangChain Academy](https://academy.langchain.com/) — Official structured video courses on LangGraph and agent engineering.
- [Pregel: A System for Large-Scale Graph Processing (Malewicz et al., Google, 2010)](https://research.google/pubs/pregel-a-system-for-large-scale-graph-processing/) — The BSP super-step computational model inspiring LangGraph's runtime.

## Internal Lesson Guides

- [what-is-langgraph.md](./what-is-langgraph.md)
- [why-langgraph.md](./why-langgraph.md)
- [langgraph-vs-langchain.md](./langgraph-vs-langchain.md)
- [core-concepts.md](./core-concepts.md)
- [architecture-overview.md](./architecture-overview.md)

## Current (`langgraph>=1.0.0`) vs Deprecated APIs

| Use This (Current v1.0) | Avoid This (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| `from langgraph.graph import StateGraph, START, END, MessagesState` | `MessageGraph` | Use `StateGraph(MessagesState)` or custom `TypedDict` inheriting `MessagesState` |
| `StateGraph(State, input_schema=..., output_schema=..., context_schema=...)` | `StateGraph(State, config_schema=...)` | `context_schema` replaces `config_schema` for typed runtime context |
| `from langgraph.checkpoint.memory import InMemorySaver` | Older `MemorySaver` alias (prefer `InMemorySaver`) | Standard in-memory checkpointer for local development and tests |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | High-level agent helper moved into `langchain.agents` in v1.0 |

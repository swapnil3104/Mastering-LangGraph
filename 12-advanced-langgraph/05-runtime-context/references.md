# References — Runtime Context

## Official Documentation

- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Official guide to `context_schema`, `Runtime`, and node dependency injection.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Distinguishing checkpointers (`InMemorySaver`) from cross-thread stores (`InMemoryStore`).
- [Streaming](https://docs.langchain.com/oss/python/langgraph/streaming) — Emitting custom events via `runtime.stream_writer` and `stream_mode="custom"`.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Authoritative signatures for `Runtime`, `StateGraph`, `BaseStore`, and `InMemoryStore`.
- [LangChain Academy](https://academy.langchain.com/) — Guided exercises on multi-tenant state and memory.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code for `langgraph/runtime.py`.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| Typed runtime context schema | `StateGraph(State, context_schema=Ctx)` | `StateGraph(State, config_schema=Ctx)` (deprecated) |
| Node context access | `def node(state: State, runtime: Runtime[Ctx]): ...` | `def node(state: State, config: RunnableConfig): config["configurable"][...]` |
| Passing per-run context | `graph.invoke(inp, context=Ctx(...))` | `graph.invoke(inp, config={"configurable": {...}})` for app dependencies |
| Accessing long-term store | `runtime.store` (or `get_store()`) | Passing store instances manually via globals or state |
| Custom stream emission | `runtime.stream_writer(payload)` (or `get_stream_writer()`) | Ad-hoc callbacks or stdout printing |

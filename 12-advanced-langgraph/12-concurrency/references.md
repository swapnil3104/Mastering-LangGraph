# References — Concurrency

## Official Documentation

- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Parallel fan-out edges, `Send`, reducers, and `RunnableConfig` options including `max_concurrency`.
- [Streaming](https://docs.langchain.com/oss/python/langgraph/streaming) — Observing concurrent tasks via `stream_mode="updates"` and `"debug"`.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Thread-level isolation via `thread_id` for concurrent overlapping runs.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Authoritative documentation for `Pregel`, `RunnableConfig`, and `Send`.
- [LangChain Academy](https://academy.langchain.com/) — Guided tutorials on parallel map-reduce execution.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of Pregel async/sync executors.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| Bounding fan-out concurrency | `config={"max_concurrency": N}` | Manual `asyncio.gather` chunks inside a single opaque node |
| Global shared limiter injection | `StateGraph(State, context_schema=Ctx)` + `Runtime[Ctx]` | Module-level globals or deprecated `config_schema` |
| Race-free parallel writes | `Annotated[T, reducer]` | Plain `LastValue` keys (raises `InvalidUpdateError`) |

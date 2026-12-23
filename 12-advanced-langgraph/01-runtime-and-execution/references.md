# References — Runtime and Execution

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level architecture of the LangGraph runtime and core primitives.
- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Defining `StateGraph`, channels, reducers, edges, `recursion_limit`, and compilation.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — How checkpoints, `StateSnapshot`, `get_state`, and `get_state_history` map to Pregel supersteps.
- [Streaming](https://docs.langchain.com/oss/python/langgraph/streaming) — Observing runtime steps with `stream_mode="debug"`, `"updates"`, and `"values"`.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Authoritative class and method signatures (`Pregel`, `CompiledStateGraph`, `StateSnapshot`).
- [LangChain Academy](https://academy.langchain.com/) — Guided LangGraph engineering courses.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code for `langgraph/pregel/` and channel implementations.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| In-memory checkpointer | `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` (retained as alias; prefer `InMemorySaver` for consistency with `InMemoryStore`/`InMemoryCache`) |
| Runtime dependency schema | `StateGraph(State, context_schema=Ctx)` | `config_schema=Ctx` (deprecated) |
| Node retry/cache options | `add_node(..., retry_policy=RetryPolicy(...), cache_policy=CachePolicy(...))` | Passing raw `retry=` or ad-hoc wrappers |
| Step persistence control | `durability="sync" \| "async" \| "exit"` | `checkpoint_during=True/False` (deprecated) |

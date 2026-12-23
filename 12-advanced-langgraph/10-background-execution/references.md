# References — Background Execution

## Official Documentation

- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Checkpointing long-running workflows so they survive restarts and interruptions.
- [Streaming](https://docs.langchain.com/oss/python/langgraph/streaming) — Async streaming (`astream`, `stream_mode="updates"|"custom"`) for real-time job progress reporting.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Thread-scoped state isolation and `aget_state` inspection.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Authoritative async API signatures (`ainvoke`, `astream`, `aget_state`).
- [LangChain Academy](https://academy.langchain.com/) — Guided courses on deploying long-running agents.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source and deployment examples.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| Async durability control | `durability="sync" \| "async" \| "exit"` | `checkpoint_during=True/False` (deprecated) |
| Async state inspection | `await graph.aget_state(config)` | Sync `get_state()` inside an async event loop |
| Checkpointer for offline tests | `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` (alias; prefer `InMemorySaver`) |
| Dependency injection into async jobs | `context_schema` + `Runtime[Ctx]` | `config_schema` (deprecated) |

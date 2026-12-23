# References — Checkpointing

## Official Documentation

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — Supersteps, checkpoints, pending writes, serialization, and checkpointer backends.
- [LangGraph Time Travel Guide](https://docs.langchain.com/oss/python/langgraph/use-time-travel) — Inspecting `StateSnapshot` chains with `get_state_history`.
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/) — `BaseCheckpointSaver`, `InMemorySaver`, `SqliteSaver`, `PostgresSaver`, and `StateSnapshot`.

## Further Learning

- [LangChain Academy](https://academy.langchain.com/) — Production persistence modules.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Checkpointer packages (`checkpoint`, `checkpoint-sqlite`, `checkpoint-postgres`).

## Current (`>=1.0.0`) vs. Deprecated / Legacy APIs

| Current (`langgraph>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` | Preferred canonical class name. |
| `langgraph-checkpoint-sqlite` / `langgraph-checkpoint-postgres` | Unmaintained custom file savers | Official packages handle migrations via `.setup()`. |
| `AsyncSqliteSaver` / `AsyncPostgresSaver` for async graphs | Sync savers inside `ainvoke()` | Prevents blocking the event loop or raising runtime errors. |

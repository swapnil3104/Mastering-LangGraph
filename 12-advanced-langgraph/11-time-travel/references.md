# References — Time Travel

## Official Documentation

- [Use Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel) — Official guide covering `get_state_history`, checkpoint replay, and forking with `update_state`.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — `StateSnapshot`, `checkpoint_id`, `parent_config`, and checkpointer backends.
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Replay safety and idempotency considerations.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Authoritative signatures for `get_state_history`, `update_state`, `StateSnapshot`, and `Overwrite`.
- [LangChain Academy](https://academy.langchain.com/) — Hands-on time-travel debugging tutorials.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of checkpoint lineage management.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| Replacing reducer keys on fork | `update_state(cfg, {"items": Overwrite([...])})` | Custom reset sentinels inside reducers |
| In-memory checkpointer | `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` (alias; prefer `InMemorySaver`) |
| Re-supplying runtime deps on replay | `graph.invoke(None, cfg, context=Ctx(...))` | Legacy `config_schema` / `configurable` app deps |

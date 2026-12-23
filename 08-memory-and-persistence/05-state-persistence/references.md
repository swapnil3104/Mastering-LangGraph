# References — State Persistence

## Official Documentation

- [LangGraph Time Travel Guide](https://docs.langchain.com/oss/python/langgraph/use-time-travel) — `get_state`, `get_state_history`, `update_state`, replay, and forking workflows.
- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — `StateSnapshot` structure, checkpoint trees, and durability concepts.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Reducers and graph execution semantics.
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/) — Exact signatures for `get_state`, `get_state_history`, and `update_state`.

## Further Learning

- [LangChain Academy](https://academy.langchain.com/) — Time-travel debugging and human-in-the-loop labs.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Pregel checkpointing implementation details.

## Current (`>=1.0.0`) vs. Deprecated / Legacy APIs

| Current (`langgraph>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `fork_cfg = graph.update_state(past_cfg, values, as_node=...)` + `graph.invoke(None, fork_cfg)` | Re-running from `START` with manually copied dicts | Preserves true parent-child lineage. |
| `snap.config["configurable"]["checkpoint_id"]` | Deprecated `thread_ts` key | `checkpoint_id` replaced `thread_ts` in modern LangGraph. |
| `InMemorySaver` | `MemorySaver` | Preferred canonical checkpointer class name. |

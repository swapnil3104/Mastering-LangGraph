# References — State Modification

## Official LangGraph Documentation

- [Time Travel Guide](https://docs.langchain.com/oss/python/langgraph/use-time-travel) — Inspecting `get_state_history()`, calling `update_state()`, and replaying or forking from historical checkpoints.
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — `StateSnapshot`, checkpoint metadata, reducers, and `thread_id`.
- [Interrupts Guide](https://docs.langchain.com/oss/python/langgraph/interrupts) — Combining in-node `interrupt()` edits with `Command(resume=...)`.

## API Reference & Additional Learning

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `get_state`, `get_state_history`, `update_state`, and `StateSnapshot`.
- [LangChain Academy](https://academy.langchain.com/) — State editing and time-travel walkthroughs.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Checkpointer and reducer tests.

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Legacy / Discouraged |
| :--- | :--- | :--- |
| Reading state history | `graph.get_state_history(config)` | Querying checkpointer tables directly |
| Resuming after `update_state` | `graph.invoke(None, updated_cfg)` | Re-invoking with the original input dict |
| Planned user edits | `interrupt()` + `Command(resume=...)` | Manual `interrupt_before` + `update_state` for normal app flows |
| Checkpointer | `InMemorySaver` | `MemorySaver` alias |

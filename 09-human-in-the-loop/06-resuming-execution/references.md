# References — Resuming Execution

## Official LangGraph Documentation

- [Interrupts Guide](https://docs.langchain.com/oss/python/langgraph/interrupts) — Resuming single and parallel interrupts with `Command(resume=...)`.
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — Sharing checkpointers across processes and managing `thread_id` lifecycles.
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Crash recovery, task durability, and idempotent resumption.
- [Time Travel Guide](https://docs.langchain.com/oss/python/langgraph/use-time-travel) — Replaying from a specific `checkpoint_id` via `invoke(None, old_cfg)`.

## API Reference & Additional Learning

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `Command`, `invoke`, `stream`, `get_state`, and `get_state_history`.
- [LangChain Academy](https://academy.langchain.com/) — Persistence, streaming, and HITL resume patterns.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Checkpointer packages (`SqliteSaver`, `PostgresSaver`).

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Legacy / Discouraged |
| :--- | :--- | :--- |
| Resuming dynamic interrupt | `graph.invoke(Command(resume=...), config)` | Manual `update_state()` + `invoke(None)` hacks |
| Resuming parallel interrupts | `Command(resume={intr.id: value})` | Passing a bare scalar when multiple interrupts are pending |
| Streaming updates | `stream(..., stream_mode="updates")` | Polling `get_state()` in a loop |
| Checkpointer (dev) | `InMemorySaver` (injected into graph builder) | Creating a hidden checkpointer inside `build_graph()` |

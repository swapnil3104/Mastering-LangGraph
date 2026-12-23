# References — Durable Execution

## Official Documentation

- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Official guide covering `durability` modes, `@entrypoint`, `@task`, determinism, and replay safety.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointers, `thread_id`, and pending-write persistence.
- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Building step-isolated `StateGraph` workflows.
- [Use Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel) — Replaying and forking from persisted durable checkpoints.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — API reference for `entrypoint`, `task`, `durability`, and `InMemorySaver`.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of `langgraph/func/`.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| Checkpoint write timing | `durability="sync" \| "async" \| "exit"` | `checkpoint_during=True/False` (deprecated) |
| Functional durable workflows | `from langgraph.func import entrypoint, task` | Manual step flags stored in custom dicts |
| In-memory checkpointer | `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` (alias; prefer `InMemorySaver`) |
| Interrupt resume | `Command(resume=value)` | Manually patching state dicts and invoking `None` |

# References — Human-in-the-Loop Fundamentals

## Official LangGraph Documentation

- [Interrupts Guide](https://docs.langchain.com/oss/python/langgraph/interrupts) — Canonical guide to dynamic `interrupt()`, `Command(resume=...)`, node replay, and HITL patterns.
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointers (`InMemorySaver`, `SqliteSaver`, `PostgresSaver`), `thread_id`, and `StateSnapshot`.
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Idempotency rules and surviving process crashes across long-running workflows.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level architecture of `StateGraph` and the Pregel execution engine.

## API Reference & Courses

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Signatures for `interrupt`, `Command`, `Interrupt`, and `StateGraph.compile`.
- [LangChain Academy](https://academy.langchain.com/) — Guided courses including HITL and persistence modules.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, release notes, and issue tracker.

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Legacy / Discouraged |
| :--- | :--- | :--- |
| Checkpointer (in-memory) | `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` (alias kept for compatibility; prefer `InMemorySaver`) |
| Pausing for human input | `interrupt(payload)` from `langgraph.types` | Static `interrupt_before` / `interrupt_after` for business logic (still useful for debugging) |
| Resuming dynamic interrupts | `Command(resume=value)` from `langgraph.types` | Manual `update_state()` + `invoke(None, config)` workarounds |
| Interrupt identifier | `Interrupt.id` | Older internal `interrupt_id` naming |

# References — Approval Workflows

## Official LangGraph Documentation

- [Interrupts Guide](https://docs.langchain.com/oss/python/langgraph/interrupts) — Building approve/reject/edit/revise loops with `interrupt()` and `Command`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Graph topology, `Command(goto=..., update=...)`, and `Literal` annotations.
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — Storing audit trails and revision checkpoints per `thread_id`.
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Ensuring long-lived approvals survive restarts without duplicate work.

## API Reference & Additional Learning

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `Command`, `interrupt`, and `StateGraph` API docs.
- [LangChain Academy](https://academy.langchain.com/) — Human-in-the-loop workflow patterns.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Community examples and release notes.

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Legacy / Discouraged |
| :--- | :--- | :--- |
| Decision routing + state update | `Command(goto=..., update=...)` | Separate `update_state()` calls from outside the graph to steer routing |
| Human approval pause | `interrupt(payload)` | Custom polling flags in state without checkpointers |
| Audit log accumulation | `Annotated[list[str], operator.add]` | Manual list concatenation risking stale reads |

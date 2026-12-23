# References — Interrupts

## Official LangGraph Documentation

- [Interrupts Guide](https://docs.langchain.com/oss/python/langgraph/interrupts) — Dynamic `interrupt()`, static breakpoints, parallel interrupts, and replay rules.
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Ensuring deterministic replay and wrapping non-deterministic calls with `@task`.
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — How checkpoints store pending interrupts and `thread_id` history.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Pregel super-step execution model.

## API Reference & Additional Learning

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `interrupt`, `Command`, `Interrupt`, `GraphInterrupt`, and `StateGraph.compile`.
- [LangChain Academy](https://academy.langchain.com/) — Hands-on interrupt and HITL modules.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Runtime implementation and tests for `GraphInterrupt` and `Command`.

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Legacy / Discouraged |
| :--- | :--- | :--- |
| Raising a pause | `from langgraph.types import interrupt` | Manually raising `NodeInterrupt` / `GraphInterrupt` in user code |
| Resuming parallel interrupts | `Command(resume={intr.id: value})` | Positional guessing across branch interrupts |
| Inspecting pending interrupts | `result["__interrupt__"]` or `state.interrupts` | Reading private checkpoint internals |
| Checkpointer | `InMemorySaver` | `MemorySaver` (alias only) |

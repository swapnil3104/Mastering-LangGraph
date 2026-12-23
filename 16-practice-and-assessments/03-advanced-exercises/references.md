# References — Advanced Exercises

- [Human-in-the-Loop & Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) — `interrupt()`, `Command(resume=...)`, and re-execution rules.
- [Use Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) — Subgraph state mapping and `Command.PARENT`.
- [Use Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel) — `get_state_history()`, `update_state()`, and replay/forking.
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Designing idempotent nodes safe under replay.
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1) — `context_schema` and `Runtime` conventions.

## Current (`>= 1.0.0`) vs Deprecated APIs

- **Current:** `StateGraph(State, context_schema=AppContext)` + `runtime: Runtime[AppContext]` (replaces deprecated `config_schema`).
- **Current:** Dynamic `interrupt()` inside nodes (preferred over brittle static `interrupt_before` breakpoints for business approvals).

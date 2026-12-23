# References — Fault Tolerance

## Official Documentation

- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Official guide to surviving transient errors, crashes, and partial failures in LangGraph.
- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Using `Command` for explicit fallback/escalation routing and `RetryPolicy` on nodes.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — How checkpoints and pending writes preserve succeeded sibling work across crashes.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — API reference for `RetryPolicy`, `Command`, `interrupt`, and `InMemorySaver`.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of retry and pending-write handling.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| Node retry policy | `add_node(..., retry_policy=RetryPolicy(...))` | Passing `retry=` alias or writing manual sleep loops inside nodes |
| Shared circuit breaker injection | `StateGraph(State, context_schema=Ctx)` + `Runtime[Ctx]` | `config_schema=Ctx` (deprecated) or module-level mutable globals |
| Fallback routing + error capture | `Command(update={"errors": [...]}, goto="fallback")` | Separate error flag + extra conditional edge |
| In-memory checkpointer | `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` (alias; prefer `InMemorySaver`) |

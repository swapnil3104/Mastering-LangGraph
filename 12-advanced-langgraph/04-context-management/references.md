# References — Context Management

## Official Documentation

- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Defining state schemas, `Overwrite`, conditional compaction routing, and input/output isolation.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — How checkpointers store state history and why shrinking working context matters for storage and latency.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Overview of short-term vs. long-term memory concepts.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Authoritative documentation for `Overwrite`, `StateGraph`, and reducers.
- [LangChain Academy](https://academy.langchain.com/) — Hands-on lessons on memory and context engineering.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Examples and implementation details.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| Replacing a reducer-backed list | `from langgraph.types import Overwrite` | Custom sentinel dicts (`{"__reset__": True}`) inside every reducer |
| Runtime dependency/config access | `StateGraph(State, context_schema=Ctx)` + `Runtime[Ctx]` | `config_schema=Ctx` (deprecated) |
| Checkpointer for offline tests | `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` (alias; prefer `InMemorySaver`) |

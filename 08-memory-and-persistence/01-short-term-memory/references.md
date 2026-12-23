# References — Short-Term Memory

## Official Documentation

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointers, supersteps, threads, and durable backends.
- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory) — Short-term thread memory patterns for conversational agents.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `MessagesState`, reducers, and `StateGraph` compilation.
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/) — Exact signatures for `InMemorySaver`, `SqliteSaver`, `PostgresSaver`, and `StateSnapshot`.

## Further Learning

- [LangChain Academy](https://academy.langchain.com/) — Hands-on LangGraph memory and persistence modules.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Checkpointer source code and integration tests.

## Current (`>=1.0.0`) vs. Deprecated / Legacy APIs

| Current (`langgraph>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` | `InMemorySaver` is the preferred name matching `InMemoryStore`. |
| `StateGraph(Schema, context_schema=Ctx)` + `Runtime[Ctx]` | `config_schema=Ctx` | Typed static runtime context replaces untyped `configurable` extras. |
| `add_messages` + `RemoveMessage` | Manual list slicing without IDs | Preserves message identity and enables safe updates/deletions. |

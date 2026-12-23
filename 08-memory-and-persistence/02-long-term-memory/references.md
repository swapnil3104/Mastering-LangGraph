# References — Long-Term Memory

## Official Documentation

- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory) — Cross-thread store patterns, semantic/episodic/procedural memory, and updating profiles.
- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — `BaseStore`, `InMemoryStore`, `PostgresStore`, and namespaces.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level LangGraph runtime and memory concepts.
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/) — `BaseStore`, `Runtime`, `Item`, and `SearchItem` API docs.

## Further Learning

- [LangChain Academy](https://academy.langchain.com/) — Long-term memory agent architecture labs.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Store implementations and examples.

## Current (`>=1.0.0`) vs. Deprecated / Legacy APIs

| Current (`langgraph>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `StateGraph(Schema, context_schema=Ctx)` + `runtime: Runtime[Ctx]` | `config_schema=Ctx` + `config["configurable"]["user_id"]` | Strongly typed run context via `context=...` kwarg. |
| `runtime.store` | Passing global store objects into nodes | Keeps graphs testable, portable, and deployment-ready. |
| `InMemoryStore` | Custom module-level Python dicts | Matches `PostgresStore` interface directly for easy promotion. |

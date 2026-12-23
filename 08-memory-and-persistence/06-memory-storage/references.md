# References — Memory Storage

## Official Documentation

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — `BaseStore`, `InMemoryStore`, `PostgresStore`, namespaces, and batch operations.
- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory) — Namespace conventions and store usage inside graphs.
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/) — `put`, `get`, `search`, `delete`, `list_namespaces`, `batch`, and `abatch`.

## Further Learning

- [LangChain Academy](https://academy.langchain.com/) — Long-term storage modeling patterns.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — `langgraph.store.base`, `memory`, and `postgres` source code.

## Current (`>=1.0.0`) vs. Deprecated / Legacy APIs

| Current (`langgraph>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `InMemoryStore` / `PostgresStore` | Ad-hoc Redis/dict wrappers inside nodes | Uniform `BaseStore` contract supports seamless promotion. |
| `runtime.store` via `context_schema` + `Runtime[Context]` | Global module singletons | Safer for testing and concurrent multi-tenant servers. |
| `filter={...}` on `store.search()` | Fetching all rows and filtering in Python loops | Pushes filtering down to Postgres JSONB in production. |

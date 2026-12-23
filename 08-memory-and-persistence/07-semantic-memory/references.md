# References — Semantic Memory

## Official Documentation

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — Semantic search configuration (`IndexConfig`, `embed`, `dims`, `fields`) on `InMemoryStore` and `PostgresStore`.
- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory) — Using semantic recall inside LangGraph agents.
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/) — `IndexConfig`, `SearchItem`, and `store.search()` parameters.

## Further Learning

- [LangChain Academy](https://academy.langchain.com/) — Semantic memory & agent recall labs.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Vector indexing tests for `InMemoryStore` and `PostgresStore`.

## Current (`>=1.0.0`) vs. Deprecated / Legacy APIs

| Current (`langgraph>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `InMemoryStore(index={"embed": ..., "dims": ..., "fields": [...]})` | Separate ad-hoc FAISS wrapper for simple user facts | Unifies KV, metadata filtering, and vectors in `BaseStore`. |
| `init_embeddings("provider:model")` or callable `embed` | Hardcoded legacy OpenAI client imports | Provider-agnostic and easily swapped with offline fakes. |
| `store.put(..., index=False)` for config keys | Embedding every JSON record indiscriminately | Reduces latency and API cost. |

# References — Embeddings

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag) — Embeddings, indexing, and similarity retrieval guide.
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Building cached, branching pipelines with `StateGraph`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Architecture and execution semantics.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete LangGraph Python API reference.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and examples.
- [LangChain Academy](https://academy.langchain.com/) — Guided courses on LangGraph and RAG.

## Foundational Papers

- Reimers & Gurevych (2019), *Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks* — Contrastive pooling for semantic similarity search.
- Kusupati et al. (2022), *Matryoshka Representation Learning* — Prefix-truncatable embeddings enabling flexible latency/storage trade-offs.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Notes |
| :--- | :--- | :--- |
| `langchain_core.embeddings.Embeddings` interface | Legacy provider imports from `langchain.embeddings` | Provider embeddings now live in dedicated partner packages (`langchain-openai`, etc.). |
| `embed_documents()` for batches + `embed_query()` for queries | Calling `embed_query()` in a loop over corpus chunks | Batching avoids rate limits and preserves asymmetric prefixes. |
| Versioned cache keys `(model_id, dim, text_hash)` | Unversioned text-only caches | Prevents silent mixing of incompatible vector spaces. |

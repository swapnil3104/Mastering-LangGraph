# References — Vector Databases

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag) — Vector store concepts, indexing, and retriever integration.
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Orchestrating conditional read/write/delete flows with `StateGraph`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — LangGraph execution model and durability.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete LangGraph Python API reference.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and examples.
- [LangChain Academy](https://academy.langchain.com/) — Guided LangGraph & RAG courses.

## Foundational Papers

- Malkov & Yashunin (2018), *Efficient and Robust Approximate Nearest Neighbor Search using Hierarchical Navigable Small World Graphs* — Original HNSW paper.
- Jégou, Douze, & Schmid (2011), *Product Quantization for Nearest Neighbor Search* — Memory compression for large-scale vector indexes.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Notes |
| :--- | :--- | :--- |
| `langchain_core.vectorstores.VectorStore` & partner packages (`langchain-chroma`, `langchain-qdrant`, `langchain-postgres`, etc.) | Legacy `langchain.vectorstores` re-exports | Vector store integrations are packaged individually for cleaner installs. |
| `as_retriever(search_kwargs={"k": 4, "filter": {...}})` | Unfiltered global searches filtered later in Python | Pushes ACL and tenant predicates into pre-filtering. |
| Explicit `dimension` & `model_id` per collection | Reusing untagged collections across models | Eliminates silent cross-model corruption. |

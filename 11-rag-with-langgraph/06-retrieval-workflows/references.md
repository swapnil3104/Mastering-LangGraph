# References — Retrieval Workflows

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag) — Core retrieval and ranking patterns.
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Parallel fan-out/fan-in edges and state channels in `StateGraph`.
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag) — Integrating retrievers inside stateful LangGraph workflows.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Execution model and superstep concurrency.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — API signatures.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and examples.

## Foundational Papers

- Cormack, Clarke, & Buettcher (2009), *Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods* — Original RRF paper ($k=60$).
- Carbonell & Goldstein (1998), *The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries* — Original MMR formulation.
- Robertson & Zaragoza (2009), *The Probabilistic Relevance Framework: BM25 and Beyond* — Authoritative BM25 reference.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Notes |
| :--- | :--- | :--- |
| LangGraph fan-out / fan-in `StateGraph` nodes | Opaque `EnsembleRetriever` / `MultiQueryRetriever` chains for complex flows | Graph nodes expose intermediate rankings (`bm25_hits`, `dense_hits`, `fused_hits`) for debugging and evaluation. |
| Separate state keys per parallel branch | Writing the same unannotated key from parallel nodes | Prevents `InvalidUpdateError` in LangGraph supersteps. |
| Explicit RRF + rerank stage | Adding raw BM25 and cosine scores together | Eliminates fragile scale mismatches. |

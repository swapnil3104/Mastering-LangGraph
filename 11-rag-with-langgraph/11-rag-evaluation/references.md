# References — RAG Evaluation

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag) — End-to-end RAG workflows and evaluation concepts.
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag) — Stateful RAG architectures to benchmark.
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Building automated evaluation & gating graphs.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — LangGraph execution model and tracing hooks.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete API signatures.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and examples.
- [LangChain Academy](https://academy.langchain.com/) — Guided courses on evaluation and LangGraph.

## Foundational Reading

- Es et al. (2023), *RAGAS: Automated Evaluation of Retrieval Augmented Generation* — Reference-free faithfulness, answer relevance, and context precision metrics.
- [Self-RAG Paper (arXiv:2310.11511)](https://arxiv.org/abs/2310.11511) — Connects runtime reflection metrics (`ISREL`, `ISSUP`, `ISUSE`) with offline eval criteria.
- [CRAG Paper (arXiv:2401.15884)](https://arxiv.org/abs/2401.15884) — Benchmarks corrective retrieval evaluation across noisy corpora.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Notes |
| :--- | :--- | :--- |
| Decoupled retrieval (`Recall@K`, `MRR`) + generation (`Faithfulness`, `Citation Validity`) eval harnesses | Manual spot-checking only | Isolates failure layers and blocks silent regressions. |
| Typed `StateGraph` CI gate returning explicit violation lists | Single opaque aggregate score | Preserves actionable diagnostics per metric and sample. |
| Golden sets versioned in Git | Ephemeral ad-hoc notebooks | Guarantees apples-to-apples comparisons across iterations. |

# References — RAG Fundamentals

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag) — Core indexing and retrieval concepts for LangChain `>=1.0.0`.
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag) — Official end-to-end guide to building stateful RAG graphs in LangGraph.
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `StateGraph`, `START`, `END`, edges, and conditional routing reference.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level architecture and execution model.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete class and method signatures.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, examples, and release notes.
- [LangChain Academy](https://academy.langchain.com/) — Guided video courses on LangGraph and RAG patterns.

## Foundational Reading

- Lewis et al. (2020), *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks* — Original formulation combining parametric generators with non-parametric dense retrieval.
- [CRAG Paper (arXiv:2401.15884)](https://arxiv.org/abs/2401.15884) — Motivates why naive RAG needs post-retrieval evaluation and fallback.
- [Self-RAG Paper (arXiv:2310.11511)](https://arxiv.org/abs/2310.11511) — Introduces reflection checks for retrieval necessity and groundedness.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Notes |
| :--- | :--- | :--- |
| `langgraph.graph.StateGraph` with `START`, `END` | `langchain.chains.RetrievalQA` | `RetrievalQA` and legacy chain wrappers are inflexible and superseded by LangGraph / `langchain>=1.0.0` patterns. |
| Explicit `retrieve -> augment -> generate` nodes | `ConversationalRetrievalChain` | Use typed graph state and LangGraph checkpointers for multi-turn RAG memory. |
| `langchain_core.documents.Document` | Custom untyped dicts without provenance | Keeping `metadata` standardized simplifies swapping retrievers and evaluators. |
| `langchain.agents.create_agent` (for agentic loops) | `langgraph.prebuilt.create_react_agent` | `create_react_agent` is deprecated in LangGraph `1.0+`; use `StateGraph` directly or `langchain.agents.create_agent`. |

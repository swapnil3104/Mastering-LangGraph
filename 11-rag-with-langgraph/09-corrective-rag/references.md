# References — Corrective RAG (CRAG)

## Foundational Paper

- Yan et al. (2024), [Corrective Retrieval Augmented Generation (arXiv:2401.15884)](https://arxiv.org/abs/2401.15884) — Introduces the lightweight retrieval evaluator, three-way action trigger (Correct / Ambiguous / Incorrect), decompose-then-recompose knowledge refinement, and web-search fallback.

## Official Documentation

- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag) — Stateful retrieval grading and rewrite patterns in LangGraph.
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Conditional branching and graph compilation.
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag) — Retrievers and document containers.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — LangGraph execution architecture.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete API signatures.
- [LangChain Academy](https://academy.langchain.com/) — Guided CRAG implementation lessons.

## Related Reading

- [Self-RAG Paper (arXiv:2310.11511)](https://arxiv.org/abs/2310.11511) — Complementary post-generation reflection and groundedness grading.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Notes |
| :--- | :--- | :--- |
| `StateGraph` with explicit `evaluate -> refine / web_fallback -> generate` | Unchecked linear `RetrievalQA` chains | Stops bad retrieval from silently reaching the generator. |
| Structured grader output (`score` / `verdict`) | Unstructured free-text LLM verdicts | Ensures deterministic branching across `correct` / `ambiguous` / `incorrect`. |
| Domain-filtered web fallback + strip refinement | Dumping raw web HTML directly into prompts | Keeps context clean and minimizes prompt injection risk. |

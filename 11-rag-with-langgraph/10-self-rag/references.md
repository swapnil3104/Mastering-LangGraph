# References — Self-RAG

## Foundational Paper

- Asai et al. (2023), [Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection (arXiv:2310.11511)](https://arxiv.org/abs/2310.11511) — Original paper defining the `Retrieve`, `ISREL`, `ISSUP`, and `ISUSE` reflection tokens.

## Official Documentation

- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag) — Stateful retrieval grading and rewrite patterns in LangGraph.
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Cycles, conditional edges, and trace reducers.
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag) — Retrieval and grounding fundamentals.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level LangGraph execution model.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete API signatures.
- [LangChain Academy](https://academy.langchain.com/) — Guided Self-RAG & CRAG modules in LangGraph.

## Related Reading

- [CRAG Paper (arXiv:2401.15884)](https://arxiv.org/abs/2401.15884) — Pre-generation corrective triage complementing Self-RAG's post-generation checks.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Notes |
| :--- | :--- | :--- |
| Explicit `StateGraph` grader nodes (`ISREL`, `ISSUP`, `ISUSE`) | Unchecked single-pass `generate` chains | Catches unsupported claims and off-topic drafts before output. |
| Deterministic checks (numbers, citations) + structured-output judge | Fragile keyword matching on free-form critique text | Improves reliability and lowers latency. |
| Bounded `max_gen_retries` -> `abstain` | Returning rejected drafts after retries fail | Preserves safety guarantees when evidence is weak. |

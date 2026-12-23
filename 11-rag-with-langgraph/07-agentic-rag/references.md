# References — Agentic RAG

## Official Documentation

- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag) — Canonical `>=1.0.0` walkthrough with retrieve, grade, rewrite, and generate nodes.
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Cycles, reducers (`operator.add`), conditional edges, and `recursion_limit`.
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag) — Building retrieval tools and indexing backends.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — StateGraph execution semantics.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete API signatures.
- [LangChain Academy](https://academy.langchain.com/) — Courses on Agentic RAG and LangGraph.

## Foundational Papers

- Yao et al. (2022), *ReAct: Synergizing Reasoning and Acting in Language Models* — Foundation for interleaved reasoning and tool calls.
- [CRAG Paper (arXiv:2401.15884)](https://arxiv.org/abs/2401.15884) — Post-retrieval grading and corrective actions.
- [Self-RAG Paper (arXiv:2310.11511)](https://arxiv.org/abs/2310.11511) — Self-reflective retrieval gating.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Notes |
| :--- | :--- | :--- |
| Custom `StateGraph` + `ToolNode` / `tools_condition` | `langchain.agents.initialize_agent` | Explicit graph edges give predictable retries and observability. |
| `langchain.agents.create_agent` (for simple ReAct loops) | `langgraph.prebuilt.create_react_agent` | `create_react_agent` is deprecated in LangGraph `1.0+`. |
| `max_rewrites` counter + `recursion_limit` | Unbounded while-loops or retry chains | Guarantees termination on unanswerable queries. |

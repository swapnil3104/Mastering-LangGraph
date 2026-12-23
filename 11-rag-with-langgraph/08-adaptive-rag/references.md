# References — Adaptive RAG

## Official Documentation

- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag) — Stateful conditional routing and RAG orchestration patterns.
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Conditional edges, state contracts, and fan-out/fan-in patterns.
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag) — Core RAG architecture and retrieval abstractions.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level LangGraph model.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete API signatures.
- [LangChain Academy](https://academy.langchain.com/) — Guided courses on Adaptive, Corrective, and Self-RAG with LangGraph.

## Foundational Papers

- Jeong et al. (2024), *Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity* — Formalizes dynamic routing across no-retrieval, single-step, and multi-step RAG.
- [CRAG Paper (arXiv:2401.15884)](https://arxiv.org/abs/2401.15884) — Post-retrieval fallback patterns often paired with Adaptive RAG.
- [Self-RAG Paper (arXiv:2310.11511)](https://arxiv.org/abs/2310.11511) — Dynamic retrieval decision signals.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Notes |
| :--- | :--- | :--- |
| `StateGraph` + `add_conditional_edges` | Legacy `MultiRouteChain` / `LLMRouterChain` | Explicit typed routing with fallback edges and full tracing. |
| `with_structured_output(RouteSchema)` | Regex-parsing freeform LLM text | Eliminates brittle route string extraction failures. |
| Hybrid rule + lightweight classifier routing | Routing everything through a slow frontier LLM | Preserves low latency and predictable routing cost. |

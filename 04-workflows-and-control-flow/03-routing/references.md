# References — Routing

## Official LangGraph Documentation

- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Official Routing workflow blueprint (classification + specialized downstream handling).
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Implementing routers with `add_conditional_edges` and `path_map`.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — Execution semantics of conditional branching and state persistence.

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `StateGraph`, `add_conditional_edges`, `Command`, and `START`/`END`.
- [LangChain Academy](https://academy.langchain.com/) — Tutorials on agentic routing patterns.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Examples and release documentation.

## Current (`>=1.0.0`) vs Legacy/Deprecated APIs

| Use (LangGraph `>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| Classifier node writing `route`/`confidence` + pure conditional edge | Unstructured string-parsing routers calling LLMs inline | Keeps classification observable, checkpointed, and testable. |
| `Literal[...]` + explicit `path_map` + `"fallback"` route | Open-ended strings without default branch | Prevents runtime crashes on unexpected labels. |
| `Command(update=..., goto=...)` for direct node-to-specialist jumps | Mixing redundant static + conditional edges | See [08-command-api](../08-command-api/README.md). |

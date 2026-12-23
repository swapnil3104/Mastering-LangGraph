# References — Send API and Map-Reduce

## Official LangGraph Documentation

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Official Map-Reduce tutorial with `Send`, private worker states, and reducer aggregation.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Official Orchestrator-Worker dynamic fan-out blueprint powered by `Send`.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — Superstep merging semantics and reducer requirements.

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `langgraph.types.Send`, `Command`, and `RunnableConfig["max_concurrency"]`.
- [LangChain Academy](https://academy.langchain.com/) — Deep dives on `Send` map-reduce workflows.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and tests for `Send`.

## Current (`>=1.0.0`) vs Legacy/Deprecated APIs

| Use (LangGraph `>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `from langgraph.types import Send` | Older internal import paths (`langgraph.constants.Send`) | `langgraph.types` is the canonical public import in v1.0+. |
| `Send(node, private_worker_dict)` + `Annotated[list[...], operator.add]` | Manual Python `for` loop inside a single node | Unlocks parallel superstep execution, streaming, and per-worker tracing. |
| Explicit empty-list guard routing to `reduce_results` | Returning `[]` from conditional edge | Returning `[]` silently stops the graph without running the reducer. |

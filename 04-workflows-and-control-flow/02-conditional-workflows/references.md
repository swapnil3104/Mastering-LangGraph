# References — Conditional Workflows

## Official LangGraph Documentation

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Conditional edges, `path_map`, conditional entry points from `START`, and branching to `END`.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — How conditional branches execute after node updates within the Pregel runtime.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Decision gates, guardrails, and deterministic control flow.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level overview of LangGraph execution.

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `StateGraph.add_conditional_edges`, `START`, `END`, and `Literal` edge hints.
- [LangChain Academy](https://academy.langchain.com/) — Hands-on lessons covering branching and routing graphs.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and examples.

## Current (`>=1.0.0`) vs Legacy/Deprecated APIs

| Use (LangGraph `>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `builder.add_conditional_edges(START, fn, path_map)` | `builder.set_conditional_entry_point(fn, path_map)` | Using `START` directly unifies entry and internal conditional edge syntax. |
| Pure router + `Literal[...]` + explicit `path_map` | Returning raw unvalidated strings with hidden side effects | Improves static analysis, Mermaid rendering, and testability. |
| `Command(update=..., goto=...)` when updating + routing atomically | Stuffing state writes into global variables inside routers | See [08-command-api](../08-command-api/README.md) for node-driven dynamic edges. |

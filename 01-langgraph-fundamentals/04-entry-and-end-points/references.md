# References — Entry and End Points

## Official Documentation

- [START and END Nodes](https://docs.langchain.com/oss/python/langgraph/graph-api#start-node) — Canonical guide to virtual `START` and `END` boundary sentinels.
- [Graph API Guide](https://docs.langchain.com/oss/python/langgraph/graph-api) — Covers normal edges, conditional entry points, and `Command` routing.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Practical patterns for branching, early exit, and graph validation.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Reference docs for `START`, `END`, `add_edge`, `add_conditional_edges`, and `Command`.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Definitions of `START` (`"__start__"`) and `END` (`"__end__"`) in `langgraph.constants`.
- [LangChain Academy](https://academy.langchain.com/) — Guided tutorials on routing and workflow boundaries.

## Current (`>=1.0.0`) vs Deprecated APIs

| Feature | Current (`langgraph>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- | :--- |
| Entry point | `builder.add_edge(START, "first")` | `builder.set_entry_point("first")` | Legacy helper is limited to simple single-entry graphs. |
| Conditional entry | `builder.add_conditional_edges(START, router, {...})` | `builder.set_conditional_entry_point(...)` | Unified API matching internal conditional edges. |
| Finish point | `builder.add_edge("last", END)` | `builder.set_finish_point("last")` | Explicit `END` edge is clearer and uniform. |
| Boundary constants | `from langgraph.graph import START, END` | Hardcoded `"__start__"` / `"__end__"` | Avoid fragile magic strings. |

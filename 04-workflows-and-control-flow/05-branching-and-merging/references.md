# References — Branching and Merging

## Official LangGraph Documentation

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Conditional branching, multi-predecessor waiting edges, and `defer=True` node execution.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — Superstep scheduling, fan-in synchronization, and channel merging.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Combining routing and parallelization safely.

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `StateGraph.add_node(..., defer=True)`, `add_edge`, and `add_conditional_edges`.
- [LangChain Academy](https://academy.langchain.com/) — Guided graph topology tutorials.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and tests for `defer` and fan-in barriers.

## Current (`>=1.0.0`) vs Legacy/Deprecated APIs

| Use (LangGraph `>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `builder.add_node("merge", fn, defer=True)` | Manual boolean `branch_done` counter hacks in state | Native `defer=True` handles uneven depths and optional conditional branches cleanly. |
| `builder.add_edge(["a", "b"], "merge")` | Separate `add_edge` lines on uneven unconditional branches | Prevents double-firing when all listed predecessors always execute. |
| `add_conditional_edges(src, fn, [possible_targets])` | Omitting possible target list when returning `list[str]` | Keeps Mermaid diagrams and static validation accurate. |

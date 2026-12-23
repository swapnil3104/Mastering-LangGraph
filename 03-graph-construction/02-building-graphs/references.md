# References — Building Graphs

Curated official documentation and design guidance for linear sequences, parallel fan-out/fan-in topologies, and barrier synchronization in LangGraph.

## 📚 Official Documentation

- [Graph API Overview — Edges](https://docs.langchain.com/oss/python/langgraph/graph-api#edges) — Normal edges, parallel fan-out, conditional edges, and entry points.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Step-by-step patterns for `add_sequence()`, parallel branches, waiting edges (`add_edge([a, b], c)`), and `defer=True`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Understanding the Pregel-inspired execution model behind super-steps.
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart) — Building your first connected node graph.

## 🔎 API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Signatures for `StateGraph.add_edge`, `StateGraph.add_sequence`, and `StateGraph.add_conditional_edges`.
- [LangChain Academy](https://academy.langchain.com/) — Visual lessons on branching, parallelization, and map-reduce workflows.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of Pregel super-step scheduling and channel reducers.

## ⚠️ Current (`langgraph>=1.0.0`) vs. Deprecated APIs

| Area | Current (`>=1.0.0`) | Deprecated / Legacy | Notes |
| :--- | :--- | :--- | :--- |
| Entry edge | `builder.add_edge(START, "first")` | `builder.set_entry_point("first")` | `START` is preferred because it works uniformly with conditional entry routing and parallel entry fan-out. |
| Exit edge | `builder.add_edge("last", END)` | `builder.set_finish_point("last")` | `END` is explicit and consistent in Mermaid/ASCII visualizations. |
| Linear chaining | `builder.add_sequence([a, b, c])` | Manual boilerplate for long linear chains | `add_sequence` registers both nodes and sequential edges in one call (use `add_edge(START, "a")` to connect the entry). |
| Barrier join | `builder.add_edge(["a", "b"], "join")` | Calling `add_edge("a", "join")` and `add_edge("b", "join")` separately | Separate edges trigger `join` as soon as *either* finishes in asymmetric graphs; list-source syntax waits for *all* listed sources. |
| Dynamic fan-out | `Send("worker", payload)` from `langgraph.types` | Hardcoding dozens of duplicate branches | Covered in detail in Module 04 (map-reduce workflows). |

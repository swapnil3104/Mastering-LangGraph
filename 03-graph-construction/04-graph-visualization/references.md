# References — Graph Visualization

Curated official documentation, rendering backends, and tooling references for inspecting and exporting LangGraph topologies.

## 📚 Official Documentation

- [Visualizing Graphs](https://docs.langchain.com/oss/python/langgraph/how-tos/visualization) — Official guide covering `draw_mermaid()`, `draw_mermaid_png()`, `draw_ascii()`, and `xray`.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Building graphs with conditional edges, subgraphs, and `destinations` metadata for accurate diagrams.
- [Graph API Overview](https://docs.langchain.com/oss/python/langgraph/graph-api) — Core graph structure represented by `CompiledStateGraph.get_graph()`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level ecosystem overview including LangGraph Studio visual debugging.

## 🔎 API Reference & External Tools

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Signatures for `get_graph`, `draw_mermaid`, `draw_mermaid_png`, and `draw_ascii`.
- [LangChain Academy](https://academy.langchain.com/) — Visual walkthroughs of LangGraph Studio and debugging topologies.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code for `langchain_core.runnables.graph_mermaid` integration and graph drawing utilities.
- [Mermaid Documentation](https://mermaid.js.org/) — Flowchart syntax, `classDef` styling, and subgraph rendering rules.
- [Mermaid Live Editor](https://mermaid.live/) — Browser tool for pasting and inspecting `.mmd` files interactively.

## ⚠️ Current (`langgraph>=1.0.0`) vs. Deprecated APIs

| Area | Current (`>=1.0.0`) | Deprecated / Legacy | Notes |
| :--- | :--- | :--- | :--- |
| Subgraph inspection | `app.get_graph(xray=True)` or `xray=1` (int depth) | Manually inspecting private builder internals | `xray` safely expands nested compiled subgraphs up to the requested depth. |
| PNG rendering backend | `draw_mermaid_png(draw_method=MermaidDrawMethod.API)` (default) or `PYPPETEER` | Relying on `pygraphviz` for basic docs | `MermaidDrawMethod.API` requires outbound internet access to Mermaid.ink; `draw_mermaid()` works 100% offline. |
| `Command` routing edges | `add_node("router", router, destinations=("a", "b"))` | Leaving dynamic `Command(goto=...)` destinations undeclared | Declaring `destinations` lets `get_graph()` draw accurate edges for dynamic routing nodes. |
| Terminal rendering | `draw_ascii()` with `grandalf` installed | Hand-drawing static ASCII comments that drift | Always handle `ImportError` gracefully when `grandalf` is not installed. |

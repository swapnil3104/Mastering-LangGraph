# 04 — Graph Visualization

Inspect, debug, and export compiled LangGraph topologies into portable Mermaid flowcharts, high-resolution PNG diagrams, and terminal ASCII art—including deep expansion of nested subgraphs with `xray=True`.

## 🎯 Learning Objectives

- Retrieve the drawable representation of any compiled graph via `app.get_graph(xray=True)`.
- Generate portable Mermaid syntax offline using `draw_mermaid()` and save it to `.mmd` files for documentation and PR reviews.
- Render visual PNG diagrams using `draw_mermaid_png()` and understand API vs. local rendering trade-offs.
- Print quick terminal diagrams with `draw_ascii()` (via optional `grandalf` dependency).
- Use topology inspection as a debugging and CI validation tool to catch orphaned nodes, missing edges, or accidental loops.

## 📋 Prerequisites

- [01 — StateGraph](../01-state-graph/README.md) & [02 — Building Graphs](../02-building-graphs/README.md): Familiarity with compiled graphs and diamond topologies.
- `langgraph>=1.0.0` installed locally to run the script.
- Optional: `pip install grandalf` for `draw_ascii()`.

## 🧠 Concepts Covered

- `CompiledStateGraph.get_graph(xray=False | True | int)`
- `Graph.draw_mermaid()` options (`with_styles`, `curve_style`, `node_colors`, `frontmatter_config`)
- `Graph.draw_mermaid_png()` options (`draw_method`, `output_file_path`, `background_color`, `padding`, `max_retries`, `retry_delay`)
- `Graph.draw_ascii()` and the optional `grandalf` dependency
- Inspecting nested subgraphs at different `xray` expansion depths
- Version-controlling `.mmd` diagram files alongside code

## 📁 Folder Contents

| File | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Complete 19-section technical guide to LangGraph visualization, `xray`, Mermaid/PNG/ASCII exports, and CI checks |
| [code/01_visualize_graph.py](./code/01_visualize_graph.py) | Exports a diamond workflow topology to Mermaid syntax and ASCII art (with graceful `grandalf` fallback) |
| [diagrams/sample_workflow.mmd](./diagrams/sample_workflow.mmd) | Styled Mermaid flowchart representing the `intake -> (branch_a | branch_b) -> merge` workflow |
| [references.md](./references.md) | Curated official docs and current (`>=1.0.0`) vs. deprecated API notes |

## 🧭 Practical Learning Sequence

1. Read [notes.md](./notes.md) to compare Mermaid, PNG, and ASCII output modes and understand how `xray` expands subgraphs.
2. Run `01_visualize_graph.py` and compare the printed Mermaid output against [diagrams/sample_workflow.mmd](./diagrams/sample_workflow.mmd).
3. Install `grandalf` (optional) and re-run to inspect the terminal ASCII rendering.
4. Complete the exercises in `exercises/` *(omitted in current layout)* to export `.mmd` files, inspect conditional/subgraph nodes, and add a CI topology check.

## ▶️ Run Commands

From the repository root:

```bash
python 03-graph-construction/04-graph-visualization/code/01_visualize_graph.py
```

Or from inside `03-graph-construction/04-graph-visualization/`:

```bash
python code/01_visualize_graph.py
```

## 🧪 Exercises Overview & Expected Outcomes

- **Beginner:** Export the Mermaid diagram produced by `01_visualize_graph.py` to a `.mmd` file and verify it renders cleanly in VS Code / GitHub / Mermaid Live Editor.
- **Intermediate:** Wrap a conditional diamond graph inside a parent graph as a subgraph, then compare `get_graph(xray=False)`, `get_graph(xray=1)`, and `get_graph(xray=True)`.
- **Advanced:** Write a headless CI topology verification helper that exports Mermaid, inspects `drawable_graph.nodes` and `drawable_graph.edges`, and asserts zero unreachable or dangling nodes.

## 📖 Official Documentation

- [Visualizing Graphs](https://docs.langchain.com/oss/python/langgraph/how-tos/visualization)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Overview](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)

---

[← Previous: 03 — Graph Invocation](../03-graph-invocation/README.md) • [Next Module: 04 — Workflows & Control Flow →](../../04-workflows-and-control-flow/README.md)

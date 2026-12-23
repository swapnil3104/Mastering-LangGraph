# Notes — 04: Graph Visualization

> **Module:** 03 — Graph Construction · **LangGraph Target:** `>=1.0.0`
>
> Learn how to inspect compiled LangGraph topologies programmatically, expand nested subgraphs with `xray=True`, and export portable Mermaid `.mmd` files, PNG diagrams, and terminal ASCII art.

---

## 1. Introduction

Because LangGraph models workflows as explicit directed graphs, your architecture is **self-documenting**. At any moment, you can ask a compiled `CompiledStateGraph` to draw itself—for pull request reviews, architecture docs, notebook exploration, or catching subtle wiring bugs before spending a single API call.

Visualizing a graph takes one line (`app.get_graph(xray=True).draw_mermaid()`), yet knowing how `xray`, rendering backends (`MermaidDrawMethod.API` vs. `PYPPETEER`), `grandalf`, and `destinations` hints interact makes visualization reliable in both offline CI pipelines and interactive notebooks.

---

## 2. What is the Concept?

**Graph Visualization** extracts a lightweight structural representation (`langchain_core.runnables.graph.Graph`) from a compiled `CompiledStateGraph` via `.get_graph(xray=...)` and renders it into human-readable formats:

- **Mermaid Syntax (`draw_mermaid()`):** Plain-text flowchart DSL that renders natively in GitHub, VS Code, Notion, Obsidian, and Mermaid Live Editor—**100% offline**.
- **PNG Image (`draw_mermaid_png()`):** Rasterized image generated either remotely via the Mermaid.ink HTTP API (default) or locally via Pyppeteer.
- **ASCII Diagram (`draw_ascii()`):** Terminal-friendly box-and-arrow art powered by the optional `grandalf` graph layout package.

---

## 3. Why It Is Important

- **Catch Bugs Visually:** Immediately spot orphaned nodes, accidental cycles, missing barrier fan-in edges, or forgotten `END` connections.
- **Living Documentation:** Exporting `.mmd` files directly from code guarantees diagrams never silently drift out of sync with production workflows.
- **Faster Team Onboarding:** New engineers grasp a 15-node multi-agent diamond topology in seconds from a Mermaid diagram versus reading hundreds of lines of Python.
- **Automated CI Structural Audits:** The `Graph` object returned by `get_graph()` exposes `.nodes` and `.edges` directly, enabling automated reachability and dead-end tests.

---

## 4. Core Concepts & Terminology

| Term | Definition |
| :--- | :--- |
| **`get_graph(xray=...)`** | Returns a drawable `Graph` snapshot of the compiled topology (`nodes` dict + `edges` list). |
| **`xray` parameter** | Controls subgraph expansion: `False` (default, collapses subgraphs), `True` (expands all nested levels), or `int` (expands up to depth `N`, e.g., `xray=1`). |
| **`draw_mermaid()`** | Returns a Mermaid flowchart string (`graph TD` / `flowchart TD`). Requires no internet and no extra dependencies. |
| **`draw_mermaid_png()`** | Returns PNG `bytes` and optionally writes to `output_file_path`. Uses `MermaidDrawMethod.API` (network) or `MermaidDrawMethod.PYPPETEER` (local headless browser). |
| **`draw_ascii()`** | Renders text art for terminal inspection. Requires `pip install grandalf`. |
| **`destinations` metadata** | Parameter on `add_node(..., destinations=("a", "b"))` telling `get_graph()` where dynamic `Command(goto=...)` nodes can jump. |
| **`.mmd` file** | Standard file extension for standalone Mermaid diagram definitions (see [diagrams/sample_workflow.mmd](./diagrams/sample_workflow.mmd)). |

---

## 5. How It Works Internally

When you call `app.get_graph(xray=True)`:

1. **Pregel Topology Walk:** LangGraph traverses the compiled graph's internal nodes, static edges, waiting/barrier edges, and conditional branch `path_map` definitions (plus any `destinations` annotations on `Command`-returning nodes).
2. **Subgraph Expansion (`xray`):** If a node wraps another compiled `CompiledStateGraph` (or `Runnable`) and `xray` is `True` or `> 0`, LangGraph recursively walks the child graph and embeds its nodes/edges inside a named subgraph group, decrementing the depth counter at each level.
3. **Neutral Graph IR:** Constructs a `langchain_core.runnables.graph.Graph` holding `nodes: dict[str, Node]` and `edges: list[Edge]`.
4. **Renderer Serialization:**
   - `draw_mermaid()` walks `nodes` and `edges`, applies optional CSS/Mermaid `classDef` styling, handles dashed lines for conditional edges, and emits valid Mermaid text.
   - `draw_mermaid_png()` passes that Mermaid string to either `https://mermaid.ink/img/...` (`MermaidDrawMethod.API`) or a local headless browser (`MermaidDrawMethod.PYPPETEER`).
   - `draw_ascii()` invokes `grandalf` (Sugiyama layout algorithm) to compute 2D character coordinates and draw box/edge glyphs.

---

## 6. Architecture & Execution Flow

The diagram below matches the exact diamond topology built in [01_visualize_graph.py](./code/01_visualize_graph.py) and exported in [diagrams/sample_workflow.mmd](./diagrams/sample_workflow.mmd):

```mermaid
flowchart TD
    START((START)) --> intake["intake"]
    intake --> branch_a["branch_a"]
    intake --> branch_b["branch_b"]
    branch_a --> merge["merge"]
    branch_b --> merge
    merge --> END((END))

    classDef boundary fill:#eef2ff,stroke:#4f46e5,stroke-width:2px,color:#1e1b4b
    classDef worker fill:#ecfdf5,stroke:#059669,stroke-width:2px,color:#064e3b
    classDef mergeNode fill:#fff7ed,stroke:#ea580c,stroke-width:2px,color:#7c2d12

    class START,END boundary
    class branch_a,branch_b worker
    class merge mergeNode
```

---

## 7. Important APIs, Classes, Methods & Parameters

### `CompiledStateGraph.get_graph`
```python
drawable_graph = app.get_graph(
    config: RunnableConfig | None = None,
    *,
    xray: int | bool = False,
) -> Graph
```
- `xray=False`: Fast, high-level view where subgraphs appear as single opaque boxes.
- `xray=True`: Fully expands nested subgraphs recursively.
- `xray=1`: Expands one level deep (ideal for huge multi-agent architectures).

### `Graph.draw_mermaid`
```python
mermaid_str: str = drawable_graph.draw_mermaid(
    *,
    with_styles: bool = True,
    curve_style: CurveStyle = CurveStyle.LINEAR,
    node_colors: NodeStyles = NodeStyles(...),
    wrap_label_n_words: int = 9,
    frontmatter_config: dict[str, Any] | None = None,
)
```

### `Graph.draw_mermaid_png`
```python
from langchain_core.runnables.graph import MermaidDrawMethod

png_bytes: bytes = drawable_graph.draw_mermaid_png(
    *,
    curve_style: CurveStyle = CurveStyle.LINEAR,
    node_colors: NodeStyles = NodeStyles(...),
    wrap_label_n_words: int = 9,
    output_file_path: str | None = None,
    draw_method: MermaidDrawMethod = MermaidDrawMethod.API,
    background_color: str = "white",
    padding: int = 10,
    max_retries: int = 1,
    retry_delay: float = 1.0,
)
```

### `Graph.draw_ascii`
```python
ascii_str: str = drawable_graph.draw_ascii()  # Raises ImportError if `grandalf` is missing
```

### Programmatic Inspection Attributes
- `drawable_graph.nodes` → `dict[str, Node]` (keys include `"__start__"`, `"__end__"`, and registered node names)
- `drawable_graph.edges` → `list[Edge]` (each `Edge` has `.source`, `.target`, `.conditional`)

---

## 8. Syntax & Code Explanations

From [01_visualize_graph.py](./code/01_visualize_graph.py):

```python
if __name__ == "__main__":
    app = build_graph()
    # xray=True expands nested subgraphs when inspecting composed workflows.
    drawable_graph = app.get_graph(xray=True)

    print("=== Mermaid Flowchart ===")
    print(drawable_graph.draw_mermaid())

    print("\n=== ASCII Diagram ===")
    try:
        print(drawable_graph.draw_ascii())
    except ImportError:
        print("Tip: install `grandalf` to enable ASCII graph printing.")
```

- **Why `try ... except ImportError` around `draw_ascii()`?** `grandalf` is an **optional** dependency not installed by default with `langgraph`. Handling `ImportError` gracefully keeps scripts runnable in minimal environments without crashing after printing Mermaid output.
- **Why inspect `diagrams/sample_workflow.mmd`?** Committing `.mmd` files keeps readable text diffs in Git whenever a node or edge changes—unlike binary `.png` files.

---

## 9. Step-by-Step Implementation

1. **Compile your graph** (`app = build_graph()`).
2. **Extract the drawable IR** with `drawable = app.get_graph(xray=True)`.
3. **Export portable Mermaid** using `mermaid = drawable.draw_mermaid()`.
4. **Save to version control** (e.g., `Path("diagrams/workflow.mmd").write_text(mermaid, encoding="utf-8")`).
5. **Optionally render PNG** in environments with internet (`draw_mermaid_png(output_file_path="diagrams/workflow.png")`) or Pyppeteer.
6. **Optionally print ASCII** in terminal sessions with `grandalf` installed.
7. **Automate checks in CI** by traversing `drawable.nodes` and `drawable.edges` to ensure every node is reachable from `"__start__"`.

---

## 10. Practical Examples (`langgraph>=1.0.0`)

### Example A — Mermaid & ASCII Export (from repo code)

See [01_visualize_graph.py](./code/01_visualize_graph.py) and [diagrams/sample_workflow.mmd](./diagrams/sample_workflow.mmd).

### Example B — Saving `.mmd` & PNG Safely with Offline Fallback

```python
from pathlib import Path
from langchain_core.runnables.graph import MermaidDrawMethod

def export_topology(app, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    graph = app.get_graph(xray=True)

    # 1. Always export deterministic, offline Mermaid source
    mmd_path = out_dir / "workflow.mmd"
    mmd_path.write_text(graph.draw_mermaid(), encoding="utf-8")

    # 2. Best-effort PNG export (API mode requires network access)
    try:
        graph.draw_mermaid_png(
            output_file_path=str(out_dir / "workflow.png"),
            draw_method=MermaidDrawMethod.API,
            max_retries=2,
            retry_delay=1.0,
        )
    except Exception as exc:
        print(f"Skipping PNG render (offline or API unavailable): {exc}")
```

---

## 11. Expected Output

> **Note:** Outputs below are **illustrative** because `langgraph` is not preinstalled in this static audit environment. Run locally with `langgraph>=1.0.0` (and optionally `grandalf`) to observe exact output.

Running `python 03-graph-construction/04-graph-visualization/code/01_visualize_graph.py`:

```text
=== Mermaid Flowchart ===
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	intake(intake)
	branch_a(branch_a)
	branch_b(branch_b)
	merge(merge)
	__end__([<p>__end__</p>]):::last
	__start__ --> intake;
	branch_a --> merge;
	branch_b --> merge;
	intake --> branch_a;
	intake --> branch_b;
	merge --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill-opacity:0

=== ASCII Diagram ===
Tip: install `grandalf` to enable ASCII graph printing.
```

*(With `grandalf` installed, the ASCII section renders connected text boxes from `__start__` through `intake`, splitting into `branch_a` and `branch_b`, converging at `merge`, and ending at `__end__`.)*

---

## 12. Real-World Applications

- **PR Architecture Diffs:** CI regenerates `.mmd` files on every PR so reviewers see exact topology changes right inside GitHub's native Mermaid renderer.
- **Multi-Agent Debugging:** Using `xray=True` exposes hidden sub-loops inside supervisor/worker subgraphs.
- **Stakeholder Design Reviews:** Exporting crisp PNGs with `draw_mermaid_png()` embeds verified workflows directly into slide decks and RFCs.
- **Static Topology Tests:** Asserting zero orphaned nodes or unintended self-loops in `pytest` without mocking LLMs or executing the graph.

---

## 13. Advantages & Limitations

**Advantages**
- Zero extra dependencies required for `draw_mermaid()`.
- Native Markdown rendering in GitHub, GitLab, VS Code, and documentation sites.
- Subgraph drill-down with `xray=bool | int`.
- Direct programmatic access to `.nodes` and `.edges` for testing.

**Limitations**
- `draw_mermaid_png()` defaults to `MermaidDrawMethod.API` (sends diagram syntax to external `mermaid.ink`—avoid in air-gapped networks or if node names contain confidential info!).
- `draw_ascii()` requires optional `grandalf` and wraps awkwardly on very wide graphs (> 120 columns).
- Dynamic routing via `Command(goto=...)` cannot be inferred automatically unless you pass `destinations=(...)` on `add_node()` (or return type hints like `Command[Literal["a", "b"]]`).

---

## 14. Common Mistakes & Troubleshooting

| Mistake | Symptom / Error | Fix |
| :--- | :--- | :--- |
| Calling `draw_ascii()` without `grandalf` | `ImportError: Install grandalf to draw graphs as ASCII` | Run `pip install grandalf` or guard with `try/except ImportError`. |
| Calling `draw_mermaid_png()` in offline CI | Network timeout / connection error from `mermaid.ink` | Use `draw_mermaid()` for offline exports or configure `MermaidDrawMethod.PYPPETEER`. |
| Subgraphs look like single black boxes | Missing internal nodes in diagram | Pass `xray=True` (or `xray=2`) to `app.get_graph(xray=True)`. |
| `Command(goto=...)` edges missing from chart | Node appears as a dead end in Mermaid | Annotate `destinations=("node_a", "node_b")` in `add_node()` or use `Command[Literal["node_a", "node_b"]]`. |
| Sending sensitive internal node names to `mermaid.ink` | Data leakage concern in enterprise envs | Use offline `draw_mermaid()` or local rendering (`PYPPETEER`). |

---

## 15. Best Practices

1. **Commit `.mmd` files, not just `.png`s:** Text diagrams diff cleanly in Git and render natively on GitHub.
2. **Always guard `draw_ascii()`** with `try ... except ImportError` in shared scripts.
3. **Prefer `draw_mermaid()` in CI/offline environments** and keep `draw_mermaid_png()` best-effort or local.
4. **Annotate dynamic `Command` nodes with `destinations`** (or `Literal` return types) so topology visualizations stay truthful.
5. **Use `xray=1` for huge multi-agent graphs** to balance clarity against visual clutter.
6. **Add a topology unit test** checking `app.get_graph(xray=True)` reachability in every production graph package.

---

## 16. Comparison with Related Concepts

| Method / Tool | Network Required? | Extra Dependency? | Best Format For |
| :--- | :--- | :--- | :--- |
| `draw_mermaid()` | No | None | Git docs, PR reviews, offline CI, notebooks |
| `draw_mermaid_png(API)` | Yes (`mermaid.ink`) | None | Quick slides, Slack/email sharing |
| `draw_mermaid_png(PYPPETEER)` | No (after browser install) | `pyppeteer` / Chromium | Air-gapped PNG generation |
| `draw_ascii()` | No | `grandalf` | Fast terminal debugging over SSH |
| **LangGraph Studio** | Local server / Cloud | LangGraph CLI / Platform | Live interactive debugging, time-travel, state inspection |

---

## 17. Key Takeaways

- Always inspect compiled graphs via **`app.get_graph(xray=True)`** to expand nested subgraphs.
- **`draw_mermaid()`** is portable, deterministic, offline, and ideal for version-controlled `.mmd` files.
- **`draw_mermaid_png()`** defaults to the external `mermaid.ink` API—handle offline failures gracefully and avoid sending sensitive names externally.
- **`draw_ascii()`** is handy in terminals but requires optional **`grandalf`**.
- Annotate dynamic `Command` routing nodes with **`destinations`** so diagrams accurately reflect runtime transitions.

---

## 18. Interview Questions & Answers

**Q1. What is the difference between `app.get_graph(xray=False)`, `xray=1`, and `xray=True`?**
> `xray=False` (default) renders each compiled subgraph as a single opaque node. `xray=1` expands only the first level of nested subgraphs (keeping deeper grandchildren collapsed). `xray=True` recursively expands every nested subgraph level into the diagram.

**Q2. Why might `draw_mermaid_png()` fail inside a corporate firewall or CI runner, and what are the alternatives?**
> By default it uses `MermaidDrawMethod.API`, which makes an HTTP request to `https://mermaid.ink`. In restricted networks, switch to offline `draw_mermaid()` (save a `.mmd` file rendered natively by GitHub/VS Code), use `MermaidDrawMethod.PYPPETEER` with a local Chromium install, or render `.mmd` via `mermaid-cli` (`mmdc`).

**Q3. Why do conditional edges appear cleanly in Mermaid diagrams, whereas `Command(goto=...)` edges sometimes disappear?**
> Static `add_conditional_edges(..., path_map=...)` declares target mappings explicitly to `StateGraph`. Nodes returning `Command(goto=...)` decide destinations inside Python code at runtime—so `get_graph()` can only draw those edges if you declare `destinations=("a", "b")` in `add_node()` or type-annotate the return type as `Command[Literal["a", "b"]]`.

**Q4. How can you write an automated unit test verifying a graph has no unreachable nodes without actually invoking an LLM?**
> Call `graph = app.get_graph(xray=True)` and run a standard BFS/DFS over `graph.edges` starting from `"__start__"`. Compare the visited node set against `set(graph.nodes.keys())`—any missing node is unreachable and can fail CI immediately.

**Q5. What security consideration applies to `MermaidDrawMethod.API`?**
> It sends the serialized Mermaid text—including every node name, subgraph label, and conditional key—to the external `mermaid.ink` service. Avoid using it for proprietary architectures with sensitive identifiers; prefer offline `draw_mermaid()` or local rendering.

**Q6. What optional package is required for `draw_ascii()`, and how should production scripts handle its absence?**
> `grandalf` is required for the Sugiyama ASCII layout algorithm. Wrap `graph.draw_ascii()` in `try ... except ImportError` and fall back to printing a helpful tip or Mermaid text.

---

## 19. Official Documentation & References

- [Visualizing Graphs](https://docs.langchain.com/oss/python/langgraph/how-tos/visualization)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Overview](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

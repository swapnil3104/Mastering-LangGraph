# 02 — Building Graphs

Compose deterministic linear pipelines (`add_edge`, `add_sequence`) and parallel diamond fan-out/fan-in topologies with barrier joins and reducer-safe concurrent state updates.

## 🎯 Learning Objectives

- Build sequential chains cleanly using both explicit `add_edge()` calls and the `add_sequence()` helper.
- Design diamond fan-out/fan-in topologies where multiple branches execute concurrently within a single Pregel super-step.
- Use list-source barrier edges (`add_edge(["a", "b"], "join")`) to synchronize parallel branches before aggregation.
- Prevent `InvalidUpdateError` by attaching reducers (e.g., `Annotated[list[str], operator.add]`) to every state key written by concurrent nodes.

## 📋 Prerequisites

- [01 — StateGraph](../01-state-graph/README.md): Building and compiling basic graphs.
- [Module 02 — State Management](../../02-state-management/README.md): Understanding reducers and concurrent merge semantics.
- `langgraph>=1.0.0` installed locally to run the code examples.

## 🧠 Concepts Covered

- Linear pipelines vs. parallel fan-out/fan-in (diamond) topologies
- `add_sequence()` shorthand for multi-step chains
- Pregel super-step scheduling and BSP (Bulk Synchronous Parallel) barrier execution
- Barrier fan-in (`add_edge([branch_a, branch_b], merge)`) vs. naive fan-in
- Deterministic aggregation of parallel results (sorting/keying)
- `defer=True` for waiting until all active parallel work settles in complex graphs

## 📁 Folder Contents

| File | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Complete 19-section technical guide to graph topologies, fan-out/fan-in, reducers, and troubleshooting |
| [code/01_linear_and_diamond_graph.py](./code/01_linear_and_diamond_graph.py) | Diamond topology analyzing text in parallel with `operator.add` reducer-safe merging |
| [references.md](./references.md) | Curated official docs and current (`>=1.0.0`) vs. deprecated API notes |

## 🧭 Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on how Pregel schedules super-steps for linear vs. diamond topologies.
2. Run `01_linear_and_diamond_graph.py` and verify the merged `Report -> chars=26, words=4` output.
3. Experiment by temporarily removing `Annotated[..., operator.add]` on `metrics` to observe `InvalidUpdateError` firsthand.
4. Complete the exercises in `exercises/` *(omitted in current layout)* to add a third parallel branch and build a multi-stage diamond pipeline.

## ▶️ Run Commands

From the repository root:

```bash
python 03-graph-construction/02-building-graphs/code/01_linear_and_diamond_graph.py
```

Or from inside `03-graph-construction/02-building-graphs/`:

```bash
python code/01_linear_and_diamond_graph.py
```

## 🧪 Exercises Overview & Expected Outcomes

- **Beginner:** Add a third parallel branch `count_vowels` and join all three branches into `assemble_report` via a barrier edge.
- **Intermediate:** Build a two-stage pipeline mixing `add_sequence()` for normalization with a diamond fan-out/fan-in analyzer and dict-based reducer merging.
- **Advanced:** Model asymmetric branch lengths (a 2-node left branch and a 1-node right branch) using a barrier join so `assemble_report` executes exactly **once**, not twice.

## 📖 Official Documentation

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Overview — Edges](https://docs.langchain.com/oss/python/langgraph/graph-api#edges)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)

---

[← Previous: 01 — StateGraph](../01-state-graph/README.md) • [Next: 03 — Graph Invocation →](../03-graph-invocation/README.md)

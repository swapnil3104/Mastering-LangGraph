# 🏗️ 03 — Graph Construction

> **Status:** ✅ *Complete — Comprehensive notes, runnable examples, exercises, diagrams, and curated references (`langgraph>=1.0.0`).*

Learn how to architect clean, modular, and production-ready LangGraph workflows using the **Graph API**. This module takes you from instantiating a `StateGraph` builder to composing linear and diamond fan-out/fan-in topologies, executing compiled graphs across synchronous/async/batch/streaming modes, and inspecting or exporting live topology diagrams.

## 🎯 Learning Objectives

By the end of this module, you will be able to:

1. Instantiate and configure `StateGraph` builders with fluent method chaining, explicit multi-statement style, and reusable graph factory functions.
2. Separate graph construction (mutable `StateGraph`) from graph execution (immutable `CompiledStateGraph` returned by `.compile()`).
3. Compose deterministic linear pipelines (`add_edge`, `add_sequence`) and parallel diamond fan-out/fan-in topologies using reducer-backed state keys.
4. Choose the right execution method—`invoke()`, `ainvoke()`, `batch()`, `abatch()`, `stream()`, or `astream()`—and configure concurrency, `RunnableConfig`, and `stream_mode`.
5. Export and inspect graph topologies using `get_graph(xray=True)`, `draw_mermaid()`, `draw_mermaid_png()`, and `draw_ascii()`.

## 📋 Prerequisites

Before starting this module, you should have completed:

- [Module 00 — Foundations](../00-foundations/README.md): Core LangGraph mental model (nodes, edges, state, Pregel super-steps).
- [Module 02 — State Management](../02-state-management/README.md): `TypedDict` schemas, `Annotated[list[...], operator.add]` reducers, and partial state updates.
- Python 3.10+ with `typing.Annotated`, `TypedDict`, and `asyncio` basics.
- `langgraph>=1.0.0` installed locally to run the Python examples (`pip install -U langgraph`).

## 🗺️ Module Architecture & Fan-Out / Fan-In Topology

```mermaid
flowchart LR
    START((START)) --> PREP["prepare\n(Sequential Entry)"]
    PREP --> A["branch_a\n(Parallel Worker)"]
    PREP --> B["branch_b\n(Parallel Worker)"]
    A --> JOIN["merge\n(Barrier Fan-In)"]
    B --> JOIN
    JOIN --> END((END))

    classDef boundary fill:#eef2ff,stroke:#4f46e5,stroke-width:2px,color:#1e1b4b
    classDef worker fill:#ecfdf5,stroke:#059669,stroke-width:2px,color:#064e3b
    classDef merge fill:#fff7ed,stroke:#ea580c,stroke-width:2px,color:#7c2d12
    class START,END boundary
    class A,B worker
    class JOIN merge
```

## 📚 Lessons & Navigation Index

| # | Subtopic Folder | Topic Focus | Core APIs | Key Artifacts |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [01-state-graph/](./01-state-graph/README.md) | Configuring `StateGraph`, fluent chaining vs. explicit style, schema registration, graph validation on `.compile()` | `StateGraph`, `add_node`, `add_edge`, `compile`, `START`, `END` | [notes.md](./01-state-graph/notes.md) · [code](./01-state-graph/code/01_state_graph_builder.py) · [references](./01-state-graph/references.md) |
| 02 | [02-building-graphs/](./02-building-graphs/README.md) | Linear chains, `add_sequence`, diamond fan-out/fan-in topologies, barrier joins, reducer-safe concurrent writes | `add_edge`, `add_sequence`, `Annotated`, `operator.add` | [notes.md](./02-building-graphs/notes.md) · [code](./02-building-graphs/code/01_linear_and_diamond_graph.py) · [references](./02-building-graphs/references.md) |
| 03 | [03-graph-invocation/](./03-graph-invocation/README.md) | Executing compiled graphs synchronously, asynchronously, in parallel batches, and via incremental streaming | `invoke`, `ainvoke`, `batch`, `abatch`, `stream`, `astream` | [notes.md](./03-graph-invocation/notes.md) · [code](./03-graph-invocation/code/01_invocation_modes.py) · [references](./03-graph-invocation/references.md) |
| 04 | [04-graph-visualization/](./04-graph-visualization/README.md) | Inspecting compiled graphs, expanding subgraphs with `xray`, and exporting Mermaid, PNG, and ASCII diagrams | `get_graph(xray=True)`, `draw_mermaid`, `draw_mermaid_png`, `draw_ascii` | [notes.md](./04-graph-visualization/notes.md) · [code](./04-graph-visualization/code/01_visualize_graph.py) · [diagram](./04-graph-visualization/diagrams/sample_workflow.mmd) · [references](./04-graph-visualization/references.md) |

## 🧭 Recommended Learning Sequence

1. **Lesson 01 — `01-state-graph/`**: Read `notes.md`, run `01_state_graph_builder.py`, and complete the factory-pattern exercises so you are fluent with `StateGraph(...).compile()`.
2. **Lesson 02 — `02-building-graphs/`**: Study how Pregel super-steps execute fan-out branches in parallel and synchronize at barrier joins (`add_edge([a, b], join)`). Run `01_linear_and_diamond_graph.py` and test what happens with vs. without a reducer.
3. **Lesson 03 — `03-graph-invocation/`**: Compare `invoke()`, `batch()`, `stream(stream_mode="updates")`, `stream(stream_mode="values")`, and `ainvoke()` using `01_invocation_modes.py`. Practice passing `max_concurrency` and combining multiple stream modes.
4. **Lesson 04 — `04-graph-visualization/`**: Run `01_visualize_graph.py`, compare its output against `diagrams/sample_workflow.mmd`, and learn to inspect nested subgraphs with `xray=True`.

## 🧪 Exercises & Expected Outcomes

Each lesson includes tiered **Beginner**, **Intermediate**, and **Advanced** exercises inside its `exercises/README.md`. Completing all four sets gives you:

- A configurable, type-safe math/pipeline graph factory with input/output schema boundaries.
- A multi-branch parallel document analyzer using reducer-safe aggregation and barrier synchronization.
- A benchmark-ready invocation harness comparing sync, async, batched (`max_concurrency`), and multi-mode streaming execution.
- An automated topology audit script that exports Mermaid `.mmd` files and verifies graph structure before deployment.

> **Note:** Code execution outputs shown in the lesson notes are clearly labeled as **illustrative** because `langgraph` is not preinstalled in static audit environments. Install `langgraph>=1.0.0` (and optionally `grandalf` for ASCII rendering) to execute all scripts locally.

## 📖 Official Documentation & References

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Overview](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Streaming Guide](https://docs.langchain.com/oss/python/langgraph/streaming)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

---

[← Previous: 02 — State Management](../02-state-management/README.md) • [Next: 04 — Workflows & Control Flow →](../04-workflows-and-control-flow/README.md)

# 01 — LangGraph Fundamentals

> **Status:** Complete — Full architectural notes, runnable Python examples, Mermaid diagrams, tiered exercises, and LangGraph v1.0 references.

Master the core API building blocks of `StateGraph`: graph architecture and Pregel super-step execution, sync and async nodes, static and fan-out/fan-in edges, `START`/`END` sentinels, compilation, checkpointers, invocation modes, and topology visualization.

## Overview

Every LangGraph workflow—from a 3-step deterministic pipeline to a cyclical multi-agent supervisor—is built from the same small set of primitives exposed by `StateGraph`:

1. **State Schema** — A typed contract (`TypedDict`, `dataclass`, or Pydantic `BaseModel`) defining the channels shared across steps.
2. **Nodes** — Python callables (sync or async) that read the current state snapshot and return partial updates.
3. **Edges** — Directed transitions (static, fan-out, fan-in, or conditional) that determine which nodes execute next.
4. **Entry & End Sentinels** — Virtual `START` and `END` markers that define graph boundaries explicitly.
5. **Compilation** — Validating the blueprint and turning it into an executable `CompiledStateGraph` with optional persistence, caching, debugging, and runtime limits.

Understanding these five building blocks thoroughly eliminates guesswork when you later move into advanced state reducers, conditional routing, memory, persistence, and human-in-the-loop workflows.

## Module Flow

```mermaid
flowchart LR
    A["01-graph-architecture<br/>StateGraph, Channels & Pregel"] --> B["02-nodes<br/>Sync/Async Callables & Config"]
    B --> C["03-edges<br/>Static, Fan-Out & Fan-In"]
    C --> D["04-entry-and-end-points<br/>START, END & Early Exit"]
    D --> E["05-graph-compilation<br/>compile(), Checkpointers & Limits"]
```

## Navigation Index

| # | Lesson Folder | Topic Focus | Notes | Code Examples | Exercises | References |
| :---: | :--- | :--- | :---: | :--- | :---: | :---: |

Additional asset:
- [01-graph-architecture/diagrams/graph_architecture.mmd](./01-graph-architecture/diagrams/graph_architecture.mmd) — Standalone Mermaid diagram of the Pregel super-step architecture.

## Learning Objectives

By completing this module, you will be able to:

- Explain how LangGraph maps a `StateGraph` onto a Pregel Bulk Synchronous Parallel (BSP) execution loop using channels and reducers.
- Design clean, single-responsibility sync and async nodes that return minimal partial state updates and receive optional `RunnableConfig` or `Runtime` context.
- Wire sequential edges, concurrent fan-out branches, and synchronized fan-in joins without triggering `InvalidUpdateError`.
- Control graph boundaries explicitly with `START` and `END` sentinels, parallel entry nodes, conditional entry routing, and multi-path early termination.
- Compile graphs into `CompiledStateGraph` instances, attach checkpointers (`InMemorySaver`), inspect saved state snapshots, tune `recursion_limit`, and choose between `invoke`, `ainvoke`, `stream`, and `batch`.
- Export and inspect compiled topologies via `draw_mermaid()` and `draw_ascii()` to catch disconnected or dead-end paths early.

## Prerequisites

- Python 3.10+ (type annotations, `TypedDict`, `Annotated`, `Literal`, `async`/`await`)
- Familiarity with dictionaries, pure functions, and basic exception handling
- Completion of [00-foundations](../00-foundations/README.md) (recommended for conceptual context)
- Environment with `langgraph>=1.0.0` (and optional `grandalf` for ASCII rendering) to execute the scripts locally:
  ```bash
  pip install "langgraph>=1.0.0" grandalf
  ```

## Recommended Learning Sequence

1. **[01-graph-architecture/](./01-graph-architecture/README.md)** — Start with the mental model: state graph vs. DAG, Pregel super-steps, and visual topology inspection.
2. **[02-nodes/](./02-nodes/README.md)** — Learn how individual computation units read state, inject config/runtime context, and emit partial deltas.
3. **[03-edges/](./03-edges/README.md)** — Connect nodes into pipelines, parallel fan-outs, and barrier fan-ins.
4. **[04-entry-and-end-points/](./04-entry-and-end-points/README.md)** — Master explicit graph entry/exit semantics, early stops, and why `START`/`END` supersede legacy helpers.
5. **[05-graph-compilation/](./05-graph-compilation/README.md)** — Bring everything together: validate, compile, attach `InMemorySaver`, inspect snapshots, and run with `debug=True` and `recursion_limit`.

## Exercises & Expected Outcomes

Each lesson suggests Beginner, Intermediate, and Advanced practice extensions — suggested practice progression:

- **01-graph-architecture:** Extend a linear pipeline, compare programmatic Mermaid output against a hand-authored diagram, and build a multi-schema (`input_schema`/`output_schema`) graph.
- **02-nodes:** Inject `RunnableConfig` flags, implement async I/O nodes, and combine `Runtime[Context]` injection with `RetryPolicy`.
- **03-edges:** Expand fan-out/fan-in branches, intentionally trigger and resolve `InvalidUpdateError`, and construct a diamond topology with separate per-branch keys vs. shared reducer keys.
- **04-entry-and-end-points:** Add conditional entry routing from `START`, implement parallel startup logging, and build a multi-gate request pipeline with multiple `END` exits.
- **05-graph-compilation:** Inspect `debug=True` Pregel traces, verify thread isolation across `thread_id`s, and handle `GraphRecursionError` and `get_state_history()` safely.

**Expected outcome:** After completing all 5 lessons and exercises, you will be comfortable designing, validating, compiling, visualizing, and debugging production-style `StateGraph` foundations in LangGraph v1.0+.

## Official Documentation & Links

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Reference Guide](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Thinking in LangGraph](https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

---

[← Previous Module: 00-foundations](../00-foundations/README.md) · [Next Module: 02-state-management →](../02-state-management/README.md)

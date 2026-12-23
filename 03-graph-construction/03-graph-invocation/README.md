# 03 — Graph Invocation

Execute compiled LangGraph workflows across synchronous, asynchronous, parallel batch, and incremental streaming modes while configuring concurrency, recursion limits, and `RunnableConfig`.

## 🎯 Learning Objectives

- Distinguish between `invoke()`, `ainvoke()`, `batch()`, `abatch()`, `stream()`, and `astream()` on `CompiledStateGraph`.
- Interpret the difference between `stream_mode="updates"` (per-node deltas) and `stream_mode="values"` (full state snapshots).
- Combine multiple stream modes (e.g., `stream_mode=["updates", "values"]`) and understand `(mode, chunk)` tuples.
- Configure runtime behavior using `RunnableConfig` (`max_concurrency`, `recursion_limit`, `configurable`, `tags`, `metadata`).

## 📋 Prerequisites

- [01 — StateGraph](../01-state-graph/README.md) & [02 — Building Graphs](../02-building-graphs/README.md): Building and compiling state graphs.
- Basic familiarity with Python `asyncio` (`async def`, `await`, `asyncio.run()`).
- `langgraph>=1.0.0` installed locally to execute the code example.

## 🧠 Concepts Covered

- Sync vs. async execution (`invoke`/`ainvoke`, `stream`/`astream`, `batch`/`abatch`)
- Stream modes: `"values"`, `"updates"`, `"messages"`, `"custom"`, `"debug"`
- Multi-mode streaming & subgraph streaming (`subgraphs=True`)
- Batch concurrency control with `max_concurrency` and error handling with `return_exceptions=True`
- `RunnableConfig`: `recursion_limit`, `configurable` (e.g., `thread_id`), callbacks, and tracing tags
- `GraphRecursionError` and graceful timeout/cancellation handling

## 📁 Folder Contents

| File | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Complete 19-section technical guide to all LangGraph invocation and streaming modes |
| [code/01_invocation_modes.py](./code/01_invocation_modes.py) | Side-by-side comparison of `invoke()`, `batch()`, `stream("updates")`, `stream("values")`, and `ainvoke()` |
| [references.md](./references.md) | Curated official docs and current (`>=1.0.0`) vs. deprecated API notes |

## 🧭 Practical Learning Sequence

1. Read [notes.md](./notes.md) to build a clear mental model of when to choose each execution method and stream mode.
2. Run `01_invocation_modes.py` and compare the exact shape of outputs emitted by `updates` vs. `values`.
3. Complete the exercises in `exercises/` *(omitted in current layout)* to practice `max_concurrency`, multi-mode streaming, and `astream` + custom stream events.
4. Check [references.md](./references.md) for current `get_stream_writer()` and `stream_mode` documentation.

## ▶️ Run Commands

From the repository root:

```bash
python 03-graph-construction/03-graph-invocation/code/01_invocation_modes.py
```

Or from inside `03-graph-construction/03-graph-invocation/`:

```bash
python code/01_invocation_modes.py
```

## 🧪 Exercises Overview & Expected Outcomes

- **Beginner:** Throttle `app.batch(...)` with `config={"max_concurrency": 2}` and pass `return_exceptions=True` to verify fault isolation.
- **Intermediate:** Switch `app.stream(...)` to `stream_mode=["updates", "values"]` and unpack `(mode, chunk)` tuples cleanly.
- **Advanced:** Build an async streaming runner using `astream()`, `stream_mode=["updates", "custom"]`, and `get_stream_writer()` to emit live progress events alongside node updates.

## 📖 Official Documentation

- [LangGraph Streaming Guide](https://docs.langchain.com/oss/python/langgraph/streaming)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Graph API Overview](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart)

---

[← Previous: 02 — Building Graphs](../02-building-graphs/README.md) • [Next: 04 — Graph Visualization →](../04-graph-visualization/README.md)

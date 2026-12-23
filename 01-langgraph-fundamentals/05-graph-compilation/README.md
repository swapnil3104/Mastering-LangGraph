# 05 — Graph Compilation

Compile a `StateGraph` blueprint into an executable `CompiledStateGraph`, attach a checkpointer (`InMemorySaver`) and optional runtime features, inspect saved snapshots, and choose the right invocation mode and `recursion_limit`.

## Overview

`builder.compile()` is the bridge between declaring a graph and running it. Calling `compile()` validates topology integrity, builds the underlying Pregel channel network, attaches persistence (`checkpointer`), long-term memory (`store`), caching (`cache`), tracing (`name`), and debug logging (`debug=True`), and returns an immutable `CompiledStateGraph` ready for `.invoke()`, `.ainvoke()`, `.stream()`, and `.batch()`.

## Learning Objectives

- Explain what structural validations and Pregel transformations occur during `builder.compile()`.
- Attach `InMemorySaver` and isolate concurrent conversations using `config["configurable"]["thread_id"]`.
- Inspect persisted checkpoints via `get_state(config)` and `get_state_history(config)`.
- Configure `recursion_limit`, `debug=True`, and `name` for safe, observable runs.
- Choose correctly among `.invoke()`, `.ainvoke()`, `.stream()`, and `.batch()`.

## Prerequisites

- Completion of [01-graph-architecture](../01-graph-architecture/README.md) through [04-entry-and-end-points](../04-entry-and-end-points/README.md).
- `langgraph>=1.0.0` installed to execute scripts locally.

## Concepts Covered

- `StateGraph.compile()` validation and options (`checkpointer`, `store`, `cache`, `interrupt_before`, `interrupt_after`, `debug`, `name`)
- `CompiledStateGraph` execution methods (`invoke`, `ainvoke`, `stream`, `astream`, `batch`, `abatch`)
- Checkpointer thread isolation and `get_state()` / `get_state_history()`
- `recursion_limit` and `GraphRecursionError`
- Reusing one `StateGraph` builder to compile stateless vs. stateful variants

## Contents

| File | Description |
| :--- | :--- |
| [README.md](./README.md) | Lesson overview, learning path, and run instructions |
| [notes.md](./notes.md) | Comprehensive 19-section guide to compilation & execution modes |
| [code/01_compile_graph.py](./code/01_compile_graph.py) | Compile both stateless and checkpointed graphs and inspect saved state |
| [references.md](./references.md) | Official docs and current (`>=1.0.0`) vs. deprecated APIs |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to understand compile-time validation, runtime options, and invocation modes.
2. Study and run [code/01_compile_graph.py](./code/01_compile_graph.py).

## Run Commands

```bash
# Compile stateless vs. checkpointed graphs and inspect state snapshot
python 01-langgraph-fundamentals/05-graph-compilation/code/01_compile_graph.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Enable `debug=True` and trace the printed Pregel planning, execution, and update logs.
- **Intermediate:** Invoke `stateful_app` across two distinct `thread_id` values and confirm snapshot isolation.
- **Advanced:** Build a cyclic counter graph, trigger `GraphRecursionError` with a small `recursion_limit`, catch it gracefully, and inspect `get_state_history(config)`.

## Official Documentation

- [Compiling Your Graph](https://docs.langchain.com/oss/python/langgraph/graph-api#compiling-your-graph)
- [Persistence & Checkpointers](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

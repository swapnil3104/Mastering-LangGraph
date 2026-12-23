# 02 — Nodes

Learn how to write clean, single-responsibility sync and async LangGraph nodes that accept state (plus optional `RunnableConfig` and `Runtime` context) and return minimal partial state updates.

## Overview

If edges are the control flow of a LangGraph workflow, **nodes** are where all actual work happens: transforming text, calling LLMs, querying databases, executing tools, validating outputs, or formatting responses. In LangGraph, nodes are ordinary Python callables (`def` or `async def`) or LangChain Runnables registered on a `StateGraph` via `add_node()`.

## Learning Objectives

- Write single-responsibility sync and async node functions that return partial state updates.
- Pass optional runtime metadata via `RunnableConfig` and typed dependencies via `Runtime[Context]` (`context_schema`).
- Configure node-level reliability and performance policies: `RetryPolicy`, `CachePolicy`, `defer`, and `destinations`.
- Avoid common node anti-patterns such as mutating state in place or overwriting untouched channels.
- Coordinate multiple cooperating nodes over a shared state schema.

## Prerequisites

- Completion of [01-graph-architecture](../01-graph-architecture/README.md).
- Python 3.10+ (`TypedDict`, `dataclass`, `async`/`await`, type hints).
- `langgraph>=1.0.0` installed to execute scripts locally.

## Concepts Covered

- Sync (`def`) vs. async (`async def`) node signatures
- Partial state updates vs. full state returns
- Optional `config: RunnableConfig` and `runtime: Runtime[Context]` injection
- `builder.add_node()` parameters (`retry_policy`, `cache_policy`, `defer`, `input_schema`, `metadata`, `destinations`)
- Multi-node decomposition and separation of pure logic from I/O

## Contents

| File | Description |
| :--- | :--- |
| [README.md](./README.md) | Lesson overview, learning path, and run instructions |
| [notes.md](./notes.md) | Comprehensive 19-section guide to LangGraph nodes |
| [code/01_basic_node.py](./code/01_basic_node.py) | Minimal single-node graph demonstrating pure partial updates |
| [code/02_multiple_nodes.py](./code/02_multiple_nodes.py) | Three cooperating nodes transforming shared `ArticleState` |
| [references.md](./references.md) | Official docs and current (`>=1.0.0`) vs. deprecated APIs |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to understand node contracts, runtime injection, and internal Pregel wrapping.
2. Study and run [code/01_basic_node.py](./code/01_basic_node.py).
3. Study and run [code/02_multiple_nodes.py](./code/02_multiple_nodes.py) to observe multi-node state collaboration.

## Run Commands

```bash
# Single-node example
python 01-langgraph-fundamentals/02-nodes/code/01_basic_node.py

# Multi-node cooperating pipeline
python 01-langgraph-fundamentals/02-nodes/code/02_multiple_nodes.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Accept `config: RunnableConfig` in `clean_text` and toggle uppercasing via `configurable.uppercase`.
- **Intermediate:** Implement an `async def` node variant and invoke the compiled graph with `await app.ainvoke(...)`.
- **Advanced:** Add a `check_title_length` node, inject a typed `context_schema` via `Runtime[Context]`, and attach a `RetryPolicy` to a simulated flaky I/O node.

## Official Documentation

- [LangGraph Nodes](https://docs.langchain.com/oss/python/langgraph/graph-api#nodes)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

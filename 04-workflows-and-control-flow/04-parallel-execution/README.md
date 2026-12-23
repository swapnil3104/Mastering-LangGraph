# 04 — Parallel Execution

> Part of [04 — Workflows & Control Flow](../README.md).

## Overview

When multiple analysis, retrieval, or validation tasks do not depend on one another, running them sequentially wastes latency. **Parallel execution** in LangGraph fans out from a single node (or `START`) to multiple branches that execute concurrently within the **same Pregel superstep**, then reconciles their writes safely using **state reducers** before moving downstream.

## Learning Objectives

- Trigger static parallel fan-out using multiple `add_edge` calls from one source node (or `START`).
- Prevent `InvalidUpdateError` conflicts by designing disjoint state keys or attaching `Annotated[..., reducer]` annotations.
- Implement custom reducers (e.g., dict-merging, deduplication, deterministic sorting) alongside `operator.add`.
- Reason about Pregel superstep barriers and deterministic state merge semantics.
- Decide when to use static parallel edges vs dynamic fan-out (`Send`, covered in [09-send-api-and-map-reduce](../09-send-api-and-map-reduce/README.md)).

## Prerequisites

- [01 — Sequential Workflows](../01-sequential-workflows/README.md) and [02 — Conditional Workflows](../02-conditional-workflows/README.md).
- Familiarity with Python `typing.Annotated`, `operator.add`, and pure functions.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Same-superstep fan-out execution
- `InvalidUpdateError` and concurrent write conflicts
- Disjoint state channels vs additive reducers (`operator.add`)
- Custom reducer functions (e.g., merging dicts, max/min, dedup)
- Synchronization / join node (`add_edge(["a", "b", "c"], "aggregate")`)
- Error isolation and deterministic aggregation

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering Pregel concurrency, reducers, `InvalidUpdateError`, Mermaid diagrams, and interview Q&A |
| [code/01_parallel_execution.py](./code/01_parallel_execution.py) | Runnable offline zero-API-key example: parallel document analyzer running sentiment, readability, keyword, and policy checks with reducers |
| [references.md](./references.md) | Curated official LangGraph docs, API references, and v1.0 API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) carefully—especially **How It Works Internally** and **State Reducers**.
2. Run [code/01_parallel_execution.py](./code/01_parallel_execution.py) and observe how four independent checks converge into a single `aggregate_report` node.
3. Complete the exercises in `exercises/` *(omitted in current layout)*, including intentionally triggering and fixing `InvalidUpdateError`.
4. Proceed to [05 — Branching and Merging](../05-branching-and-merging/README.md) for diamond topologies and uneven branch depths.

## Running the Example

```bash
python code/01_parallel_execution.py
```

Or from the repository root:

```bash
python 04-workflows-and-control-flow/04-parallel-execution/code/01_parallel_execution.py
```

## Exercises Overview & Expected Outcomes

Exercises lead you from adding a parallel metric node with reducer merging (Beginner), to diagnosing and fixing a deliberate `InvalidUpdateError` conflict using custom reducers (Intermediate), to building a parallel multi-validator scoring pipeline with quorum voting and deterministic ordering (Advanced).

## Official Documentation Links

- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide — Parallelization](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

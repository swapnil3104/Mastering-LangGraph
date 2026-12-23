# 09 — Send API and Map-Reduce

> Part of [04 — Workflows & Control Flow](../README.md).

## Overview

Static parallel fan-out works when the number of branches is fixed at compile time. When the number of parallel tasks depends on **runtime data**—summarizing *N* uploaded documents, researching *K* generated sub-questions, or analyzing *M* code files—you need LangGraph's **`Send` API** (`from langgraph.types import Send`). `Send(node_name, worker_payload)` dynamically spawns one independent worker instance per item in the same superstep, then reduces all outputs into the parent state.

## Learning Objectives

- Spawn a runtime-determined number of parallel workers using `Send(node_name, payload)` from a conditional edge (or `Command(goto=[Send(...)])`).
- Design separate **parent state** (`OverallState`) and **private worker state** (`WorkerState`) schemas so each worker receives only its own item.
- Aggregate variable-length worker outputs cleanly using `Annotated[list[...], operator.add]` or custom reducers.
- Handle edge cases safely: empty input lists (`items == []`), worker errors, and deterministic ordering in the reducer/synthesizer.
- Recognize when to pair `Send` with subgraphs or structured planners (Orchestrator-Worker pattern).

## Prerequisites

- [04 — Parallel Execution](../04-parallel-execution/README.md) (supersteps and reducers).
- [05 — Branching and Merging](../05-branching-and-merging/README.md) (synchronization).
- [08 — Command API](../08-command-api/README.md) (`langgraph.types`).
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Dynamic map-reduce (`Split / Plan -> Map via Send -> Reduce / Synthesize`)
- `Send(node: str, arg: Any)` mechanics
- Private worker state vs shared reducer state
- Handling the empty-fan-out edge case (`[]`)
- Deterministic post-reduce sorting (since parallel completion order isn't guaranteed)
- `Send` from conditional edges vs `Command(goto=[Send(...)])`

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering `Send`, map-reduce internals, empty-list edge case, Mermaid diagrams, pitfalls, and interview Q&A |
| [code/01_send_api_and_map_reduce.py](./code/01_send_api_and_map_reduce.py) | Runnable offline zero-API-key example: dynamic document map-reduce analyzer using `Send`, private `WorkerState`, reducer aggregation, and empty-list guard |
| [references.md](./references.md) | Curated official LangGraph docs, API references, and v1.0 API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) carefully—especially **Private Worker State** and **Handling Empty Input Lists**.
2. Run [code/01_send_api_and_map_reduce.py](./code/01_send_api_and_map_reduce.py) across a 4-document batch, a 1-document batch, and an empty `[]` batch.
4. Finish the module with [10 — Workflow Design Patterns](../10-workflow-design-patterns/README.md).

## Running the Example

```bash
python code/01_send_api_and_map_reduce.py
```

Or from the repository root:

```bash
python 04-workflows-and-control-flow/09-send-api-and-map-reduce/code/01_send_api_and_map_reduce.py
```

## Exercises Overview & Expected Outcomes

Exercises lead you from adding per-worker metadata and filtering (Beginner), to building a two-phase planner-plus-map-reduce research simulator using `Command(goto=[Send(...)])` (Intermediate), to implementing a fault-tolerant chunked map-reduce pipeline with partial failure isolation and deterministic ranking (Advanced).

## Official Documentation Links

- [LangGraph Graph API — Use Guide (`Send` / Map-Reduce)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide — Orchestrator-Worker](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

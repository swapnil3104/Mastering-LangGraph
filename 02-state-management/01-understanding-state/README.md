# 01 — Understanding State

Learn how shared state acts as the single source of truth across every node in a LangGraph workflow, how LangGraph models state fields as independent channels across super-steps, and how to design minimal, serializable state snapshots.

## Topic Overview

In LangGraph, every node receives the current graph state, performs focused work, and returns an update payload representing only the fields it changed. Understanding this shared-state lifecycle is the foundation for every advanced LangGraph capability—parallel fan-out, checkpointing, time-travel replay, human-in-the-loop interrupts, and multi-agent coordination.

## Learning Objectives

By the end of this lesson, you will be able to:

- Explain the difference between stateless function pipelines and stateful Pregel-inspired graph execution.
- Describe how state snapshots move through discrete **super-steps** and per-key **channels**.
- Design clean, minimal, JSON/msgpack-serializable state schemas.
- Trace how `StateGraph(OrderState)` initializes, reads, updates, and emits final state on `.invoke()`.

## Prerequisites

- [01 — LangGraph Fundamentals](../../01-langgraph-fundamentals/README.md) (`StateGraph`, nodes, edges, `START`/`END`).
- Basic Python `typing.TypedDict` knowledge.

## Concepts Covered

- Shared state as a single source of truth
- Super-step execution & checkpoint snapshots
- Internal channel abstraction (`LastValue` default overwrite vs `BinaryOperatorAggregate`)
- Serializable vs non-serializable state fields (avoiding DB connections/open handles)
- Minimal state vs derived state anti-patterns

## Lesson Contents

| File | Description |
| :--- | :--- |
| [README.md](./README.md) | Lesson overview, objectives, run commands, and navigation |
| [notes.md](./notes.md) | Comprehensive 19-section guide to LangGraph state fundamentals & internals |
| [code/01_basic_state.py](./code/01_basic_state.py) | Sequential `OrderState` graph demonstrating shared state flow |
| [references.md](./references.md) | Curated official docs and current (`>=1.0.0`) vs deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on the super-step lifecycle and channel model.
2. Study and run [code/01_basic_state.py](./code/01_basic_state.py).
4. Review [references.md](./references.md) and proceed to [02 — State Schema](../02-state-schema/README.md).

## Running the Code

```bash
python 02-state-management/01-understanding-state/code/01_basic_state.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Extend `OrderState` with `discount_rate: float` and apply it in `calculate_total`.
- **Intermediate:** Insert a `validate_order` guard node before `calculate_total` to reject invalid quantities.
- **Advanced:** Build a multi-stage fulfillment state graph with audit timestamps, error tracking, and clean separation of serializable vs runtime-only dependencies.

**Outcome:** You will consistently design small, replay-safe state dicts with explicit field ownership.

## Navigation

- **Module Index:** [02 — State Management](../README.md)
- **Next Lesson:** [02 — State Schema](../02-state-schema/README.md)

## Official Documentation

- [LangGraph Graph API — State](https://docs.langchain.com/oss/python/langgraph/graph-api#state)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)

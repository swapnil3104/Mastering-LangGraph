# 11 — Time Travel

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

Because LangGraph persists an immutable checkpoint after every Pregel superstep, execution history forms a **navigable, forkable timeline**. **Time travel** lets you inspect past snapshots (`get_state_history`), replay a historical step (`invoke(None, checkpoint_config)`), or edit state at a past checkpoint (`update_state`) to **fork an alternate timeline**—without mutating or erasing the original run.

## Learning Objectives

- Walk a thread's checkpoint lineage in reverse chronological order with `get_state_history(config)`.
- Replay execution deterministically from any past `checkpoint_id` using `graph.invoke(None, checkpoint_cfg)`.
- Edit historical state cleanly via `graph.update_state(checkpoint_cfg, values, as_node=...)` to **fork** a new branch.
- Understand how `Overwrite`, `as_node`, and non-idempotent side effects interact with time travel.

## Prerequisites

- Understanding of checkpoints and supersteps ([01 — Runtime and Execution](../01-runtime-and-execution/README.md)).
- Familiarity with durable execution and side-effect safety ([09 — Durable Execution](../09-durable-execution/README.md)).

## Concepts Covered

- `StateSnapshot` fields: `.values`, `.next`, `.config`, `.parent_config`, `.metadata`, `.tasks`
- `get_state_history(config)` ordering (newest → oldest)
- Exact replay (`graph.invoke(None, historical_config)`)
- State forking (`update_state(...)` returning a new `checkpoint_id` config)
- `as_node` semantics and preserving original lineage untouched

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive notes on checkpoint history, replay vs. fork, `as_node`, Mermaid diagrams, and interview Q&As |
| [code/01_time_travel.py](./code/01_time_travel.py) | Runnable offline demo showing original run, history inspection, exact replay, and state fork with alternate outcome |
| [references.md](./references.md) | Curated official docs and LangGraph `>=1.0.0` time-travel API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on the fork timeline Mermaid diagram.
2. Run the offline example:
   ```bash
   python code/01_time_travel.py
   ```
3. Verify that editing state at step 1 creates a **new** `checkpoint_id` producing an alternate downstream result while the original final checkpoint remains intact in history!
4. Review [references.md](./references.md) for official docs links.

## Expected Outcomes

After completing this topic, you can debug production agent failures post-mortem, test counterfactual "what-if" edits, and support human corrections mid-history without losing auditability.

## Official Documentation

- [Use Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

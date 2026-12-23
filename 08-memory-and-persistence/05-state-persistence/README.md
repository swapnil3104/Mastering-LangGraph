# 05 — State Persistence

> Part of [08 — Memory & Persistence](../README.md).

Master LangGraph's **state inspection, replay, and time-travel forking** APIs: `get_state()`, `get_state_history()`, `update_state(..., as_node=...)`, `checkpoint_id` targeting, and durability modes.

---

## Learning Objectives

- Inspect live and historical state snapshots using `get_state()` and `get_state_history()`.
- Replay execution from any prior `checkpoint_id` by invoking `graph.invoke(None, past_config)`.
- Fork an immutable execution tree using `graph.update_state(past_config, values, as_node=...)`.
- Explain why original checkpoint branches remain preserved after forking.

## Prerequisites

- Completion of [03 — Checkpointing](../03-checkpointing/README.md) and [04 — Thread Management](../04-thread-management/README.md).
- Basic familiarity with immutable linked lists / trees and state reducers.
- Python 3.10+ with `langgraph>=1.0.0`.

## Concepts Covered

- `StateSnapshot` anatomy (`values`, `next`, `config`, `metadata`, `parent_config`, `tasks`)
- Replay vs. Fork semantics
- `update_state(config, values, as_node=...)` and reducer application
- `checkpoint_id` selection for deterministic debugging
- Durability trade-offs (`"sync"`, `"async"`, `"exit"` concepts in LangGraph persistence)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering time travel, forking, durability, Mermaid diagram, and Q&A |
| [`code/01_state_persistence.py`](./code/01_state_persistence.py) | Offline runnable example demonstrating replay, branching fork, and history preservation |
| [references.md](./references.md) | Official time-travel docs and Current vs. Deprecated API notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) sections 1–8 carefully, focusing on the Replay vs. Fork diagram.
2. Run [`code/01_state_persistence.py`](./code/01_state_persistence.py) and trace the branched checkpoint IDs.
4. Review [references.md](./references.md).

## Run the Example

```bash
python 08-memory-and-persistence/05-state-persistence/code/01_state_persistence.py
```

## Exercises Overview & Expected Outcomes

You will compare two forked branches from the same historical snapshot, handle `as_node` disambiguation, and implement a human-edit correction helper.

## Official Documentation

- [LangGraph Time Travel Guide](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

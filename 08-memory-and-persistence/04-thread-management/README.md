# 04 — Thread Management

> Part of [08 — Memory & Persistence](../README.md).

Learn how to design, isolate, index, inspect, and safely delete **threads** (`thread_id` and `checkpoint_ns`) in multi-user LangGraph applications.

---

## Learning Objectives

- Design collision-free, multi-tenant `thread_id` naming conventions.
- Explain how `thread_id` and `checkpoint_ns` work together inside checkpointers (including subgraphs).
- Build a lightweight thread registry to list a user's active conversations.
- Delete individual threads safely using `checkpointer.delete_thread(thread_id)` for retention and GDPR compliance.

## Prerequisites

- Completion of [03 — Checkpointing](../03-checkpointing/README.md).
- Basic understanding of multi-tenant SaaS data isolation.
- Python 3.10+ with `langgraph>=1.0.0`.

## Concepts Covered

- `thread_id` scoping vs. `user_id` scoping
- `checkpoint_ns` for subgraph isolation
- Listing/indexing threads outside the checkpointer
- `get_state()` / `get_state_history()` for empty vs. active threads
- Thread lifecycle, TTL retention, and `delete_thread()`

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering thread naming, isolation, lifecycle, Mermaid diagram, and Q&A |
| [`code/01_thread_management.py`](./code/01_thread_management.py) | Offline runnable example with multi-tenant thread registry and safe deletion |
| [references.md](./references.md) | Official docs and Current vs. Deprecated API notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to separate `thread_id`, `user_id`, and `checkpoint_ns`.
2. Run [`code/01_thread_management.py`](./code/01_thread_management.py) and observe deletion isolation.
4. Review [references.md](./references.md).

## Run the Example

```bash
python 08-memory-and-persistence/04-thread-management/code/01_thread_management.py
```

## Exercises Overview & Expected Outcomes

You will implement authorization checks preventing cross-user thread access, add idle-thread TTL pruning, and simulate starting fresh sub-threads for branched tasks.

## Official Documentation

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

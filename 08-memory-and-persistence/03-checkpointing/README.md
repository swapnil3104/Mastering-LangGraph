# 03 — Checkpointing

> Part of [08 — Memory & Persistence](../README.md).

Understand how LangGraph captures **superstep checkpoints**, how `StateSnapshot` chains link together, and how to swap `InMemorySaver`, `SqliteSaver`, and `PostgresSaver` cleanly between development and production.

---

## Learning Objectives

- Explain what a checkpoint stores (`channel_values`, `channel_versions`, `versions_seen`, `pending_writes`, and `metadata`).
- Trace the parent-child linked list of `checkpoint_id` snapshots created across a multi-node graph.
- Compare `InMemorySaver`, `SqliteSaver`, and `PostgresSaver` (sync and async variants) on durability, concurrency, and setup.
- Structure your graph factory to accept any `BaseCheckpointSaver` for clean testing and promotion.

## Prerequisites

- Completion of [01 — Short-Term Memory](../01-short-term-memory/README.md).
- Basic familiarity with SQLite/PostgreSQL connection strings and Python context managers.
- Python 3.10+ with `langgraph>=1.0.0`.

## Concepts Covered

- Superstep commit semantics and `pending_writes`
- `StateSnapshot` fields (`values`, `next`, `config`, `metadata`, `parent_config`, `created_at`)
- `InMemorySaver`, `SqliteSaver` / `AsyncSqliteSaver`, and `PostgresSaver` / `AsyncPostgresSaver`
- Backend initialization (`from_conn_string`, `.setup()`) and serialization rules

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide to checkpointer internals, backends, Mermaid diagram, and Q&A |
| [`code/01_checkpointing.py`](./code/01_checkpointing.py) | Offline runnable pipeline verifying superstep snapshots and parent-child linkage |
| [references.md](./references.md) | Official persistence docs and backend comparison notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to understand checkpoint payloads and backend trade-offs.
2. Run [`code/01_checkpointing.py`](./code/01_checkpointing.py) and inspect the printed snapshot chain.
4. Review [references.md](./references.md) before choosing a production database backend.

## Run the Example

```bash
python 08-memory-and-persistence/03-checkpointing/code/01_checkpointing.py
```

## Exercises Overview & Expected Outcomes

You will inspect parallel-branch checkpointing, build an environment-driven checkpointer factory, and simulate crash-recovery behavior via `pending_writes`.

## Official Documentation

- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Time Travel Guide](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

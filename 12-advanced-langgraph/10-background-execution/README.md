# 10 — Background Execution

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

Some LangGraph runs take seconds or minutes—deep research synthesis, batch document audits, or long tool loops. Blocking an HTTP request thread until `graph.invoke(...)` finishes causes gateway timeouts and poor UX. **Background execution** submits graph runs asynchronously, tracks live progress via unique `thread_id` / `run_id` handles, supports **graceful cancellation**, and isolates concurrent background jobs safely.

## Learning Objectives

- Distinguish **inline foreground execution** from **non-blocking background execution** (`asyncio.create_task` locally; queue/workers or LangGraph Platform runs in production).
- Track job status (`queued → running → completed | failed | cancelled`) alongside live checkpoint progress.
- Support cooperative **cancellation** (`task.cancel()`) while preserving completed checkpoints.
- Isolate concurrent jobs by giving every job its own unique `thread_id`.

## Prerequisites

- Understanding of durable checkpoints ([09 — Durable Execution](../09-durable-execution/README.md)).
- Working knowledge of Python `asyncio` tasks and cancellation.

## Concepts Covered

- Non-blocking submission returning a handle (`run_id`, `thread_id`) immediately
- In-process `asyncio.create_task` vs. distributed worker queues (Celery/Redis/LangGraph Platform)
- Streaming/polling progress snapshots via `get_state` / `astream`
- Safe cooperative cancellation & `asyncio.CancelledError`
- Per-job `thread_id` isolation and bounded background worker queues

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive notes on background job lifecycle, cancellation, production architectures, diagrams, and interview Q&As |
| [code/01_background_execution.py](./code/01_background_execution.py) | Runnable offline async demo with a background job runner, status polling, thread isolation, and cancellation |
| [references.md](./references.md) | Curated official docs and LangGraph `>=1.0.0` async/streaming API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to compare in-process `asyncio` tasks with durable external queues.
2. Run the offline example:
   ```bash
   python code/01_background_execution.py
   ```
3. Inspect how two background jobs execute concurrently without state leakage while a third job cancels cleanly mid-flight.
4. Review [references.md](./references.md) for current docs links.

## Expected Outcomes

After completing this topic, you can design responsive API endpoints that dispatch long-running LangGraph jobs asynchronously, expose progress polling, and handle cancellation safely.

## Official Documentation

- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [Streaming](https://docs.langchain.com/oss/python/langgraph/streaming)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

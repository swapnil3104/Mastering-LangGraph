# 09 — Durable Execution

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

Long-running workflows—human approvals taking hours, multi-step financial reconciliations, or research agents running dozens of tool calls—must survive process restarts, crashes, and transient outages **without losing progress or repeating side effects**. **Durable execution** in LangGraph combines persistent **checkpointers**, explicit **`durability` modes** (`"sync"`, `"async"`, `"exit"`), **idempotent `@task` boundaries**, and the **`@entrypoint`** Functional API.

## Learning Objectives

- Understand LangGraph's three durability modes: **`"sync"`**, **`"async"`**, and **`"exit"`** (replacing legacy `checkpoint_during`).
- Guarantee side effects execute **at most once** during replay by wrapping non-deterministic/external operations in **`@task`** or dedicated nodes with idempotency keys.
- Resume crashed or interrupted workflows cleanly using `invoke(None, config)` or `Command(resume=...)`.
- Compare `StateGraph` durability with the Functional API (`@entrypoint` + `@task`).

## Prerequisites

- Understanding of checkpoints and superstep commit boundaries ([01 — Runtime and Execution](../01-runtime-and-execution/README.md)).
- Familiarity with retries ([08 — Retries and Timeouts](../08-retries-and-timeouts/README.md)).

## Concepts Covered

- `durability="sync" | "async" | "exit"` trade-offs (safety vs. latency)
- `@entrypoint(checkpointer=...)` and `@task` (`from langgraph.func import entrypoint, task`)
- Determinism rules on replay (avoid raw `random`/`uuid`/side effects outside `@task`)
- Idempotency keys for external APIs
- Resuming interrupted/failed threads via `Command(resume=...)` and `invoke(None, config)`

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive notes on durability modes, `@entrypoint`/`@task`, replay determinism, diagrams, and interview Q&As |
| [code/01_durable_execution.py](./code/01_durable_execution.py) | Runnable offline demo of `@entrypoint`/`@task` crash recovery without re-running completed tasks, plus `durability` mode usage |
| [references.md](./references.md) | Curated official docs and LangGraph `>=1.0.0` vs. deprecated durability API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on the three `durability` modes and the replay-determinism rules.
2. Run the offline example:
   ```bash
   python code/01_durable_execution.py
   ```
3. Verify that when task 2 crashes and the workflow resumes on the same `thread_id`, task 1 is **NOT** re-executed—its memoized checkpointed result is replayed!
4. Review [references.md](./references.md) for current docs links.

## Expected Outcomes

After completing this topic, you can build crash-resilient, side-effect-safe LangGraph workflows tuned precisely for your latency vs. durability requirements.

## Official Documentation

- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

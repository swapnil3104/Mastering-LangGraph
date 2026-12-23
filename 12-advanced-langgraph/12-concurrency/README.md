# 12 — Concurrency

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

LangGraph executes independent branches and `Send` map-reduce workers **concurrently within each superstep**—dramatically lowering end-to-end latency for I/O-bound agent workloads. Unbounded parallelism, however, quickly triggers **LLM rate limits (HTTP 429)**, exhausts database pools, or raises `InvalidUpdateError` on shared unreduced keys. **Concurrency control** teaches you to maximize safe throughput with **`max_concurrency`**, **race-free reducers**, **async event-loop hygiene**, and **thread isolation**.

## Learning Objectives

- Control intra-superstep parallelism with `config={"max_concurrency": N}`.
- Combine dynamic `Send` fan-out with bounded `max_concurrency` to respect upstream rate limits.
- Prevent write conflicts across concurrent branches using reducers (`Annotated[T, reducer]`).
- Isolate concurrent user sessions cleanly via distinct `thread_id`s and avoid shared mutable globals.

## Prerequisites

- Understanding of supersteps and barriers ([01 — Runtime and Execution](../01-runtime-and-execution/README.md)).
- Familiarity with `Send` fan-out ([03 — Dynamic Routing](../03-dynamic-routing/README.md)) and custom reducers ([06 — Custom Reducers](../06-custom-reducers/README.md)).

## Concepts Covered

- Sync thread-pool vs. async `asyncio` concurrency inside Pregel
- Bounding parallel task execution via `max_concurrency`
- Measuring true peak in-flight concurrency
- Avoiding `InvalidUpdateError` via reducers vs. disjoint keys
- Overlapping runs across independent `thread_id`s and rate-limit safety

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Deep-dive notes on Pregel concurrency, `max_concurrency`, rate-limit safety, diagrams, and interview Q&As |
| [code/01_concurrency.py](./code/01_concurrency.py) | Runnable offline async demo proving `Send` fan-out respects `max_concurrency=2` while staying race-free |
| [references.md](./references.md) | Curated official docs and LangGraph `>=1.0.0` concurrency API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on how `max_concurrency` bounds parallel `Send` tasks inside a single superstep.
2. Run the offline example:
   ```bash
   python code/01_concurrency.py
   ```
3. Notice how 6 dynamic workers execute simultaneously *capped at 2 in-flight tasks at a time* with zero lost updates.
4. Review [references.md](./references.md) for current docs links.

## Expected Outcomes

After completing this topic, you can safely parallelize multi-tool and map-reduce LangGraph workflows while protecting downstream APIs and preventing state races.

## Official Documentation

- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Streaming](https://docs.langchain.com/oss/python/langgraph/streaming)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

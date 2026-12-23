# 07 — Parallel Agents

> ← [06 — Agent Communication](../06-agent-communication/README.md) • [Module Home](../README.md) • [08 — Specialized Agents](../08-specialized-agents/README.md) →

## Overview

**Parallel Agents** cut multi-agent latency dramatically by executing independent specialists or dynamic worker batches concurrently within the same LangGraph superstep. Master **static fan-out/fan-in**, **dynamic `Send()` map-reduce**, **deterministic pure reducers**, partial failure isolation, and `max_concurrency` throttling.

## Learning Objectives

- Distinguish static compile-time fan-out from dynamic runtime `Send()` map-reduce.
- Eliminate `InvalidUpdateError` and completion-order flakiness with pure sorted reducers.
- Handle empty-input short-circuits and partial branch failures gracefully.
- Throttle concurrent LLM calls safely with `config={"max_concurrency": N}`.

## Prerequisites

- [06 — Agent Communication](../06-agent-communication/README.md)
- Familiarity with `StateGraph`, `Annotated` reducers, and conditional edges.

## Concepts Covered

- BSP superstep concurrency in LangGraph
- `Send(node, payload)` with isolated `WorkerInput` schemas
- Deterministic `merge_by_task_id` pure reducer
- Partial failure isolation (`status="ok" | "error"`)
- Empty-batch routing and rate-limit concurrency caps

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering static/dynamic fan-out, Mermaid diagrams, reducers, pitfalls, and interview Q&As |
| [code/01_parallel_agents.py](./code/01_parallel_agents.py) | Runnable offline `Send()` map-reduce demo with sorted reducer, partial failure tolerance, and empty-list handling |
| [references.md](./references.md) | Official docs and current vs. deprecated API matrix |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) Sections 1–6 to see how `Send()` executes inside a superstep.
2. Run [code/01_parallel_agents.py](./code/01_parallel_agents.py) and inspect the deterministic sorted merge.
3. Study Sections 8 and 14 for `InvalidUpdateError`, ordering bugs, and empty-list handling.

## Run the Example

```bash
python 10-multi-agent-systems/07-parallel-agents/code/01_parallel_agents.py
```

*(Requires `langgraph >= 1.0.0`. Zero API keys or network required.)*

## Exercises Overview & Expected Outcomes

Exercises progress from building a static 3-lens code-review fan-out (Beginner), to adding a retry pass for only the `status="error"` items using a second `Send()` wave (Intermediate), to implementing a Best-of-N parallel scoring/voting aggregator (Advanced).

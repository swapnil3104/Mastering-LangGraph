# 02 — Intermediate Exercises

Bridge from simple state graphs to production control-flow and persistence patterns: parallel fan-out/fan-in with custom reducers, `Command` combined update-and-route, `Send` map-reduce fan-out, and thread-scoped checkpointing with `InMemorySaver`.

## Learning Objectives

- Run parallel branches safely without triggering `InvalidUpdateError`.
- Write custom commutative/idempotent reducers (e.g., deduplicating list merges).
- Use `Command(update=..., goto=...)` to simplify multi-step routing nodes.
- Implement dynamic map-reduce workflows using `Send`.
- Persist and isolate multi-turn state per `thread_id` with `InMemorySaver`.

## Prerequisites

- [01 — Beginner Exercises](../01-beginner-exercises/README.md)
- [04 — Workflows & Control Flow](../../04-workflows-and-control-flow/README.md)
- [08 — Memory & Persistence](../../08-memory-and-persistence/README.md)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Detailed concepts, diagrams, and debugging patterns for intermediate drills |
| [code/01_intermediate_solutions.py](./code/01_intermediate_solutions.py) | Offline reference solutions covering reducers, `Send`, `Command`, and checkpoints |
| [references.md](./references.md) | Official docs for parallel execution, `Command`, `Send`, and persistence |

## Run the Example

```bash
python 16-practice-and-assessments/02-intermediate-exercises/code/01_intermediate_solutions.py
```

## Official Documentation

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)

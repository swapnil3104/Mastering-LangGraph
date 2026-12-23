# 03 — Advanced Exercises

Practice production-grade LangGraph capabilities: human-in-the-loop `interrupt()` / `Command(resume=...)`, subgraph isolation with `Command.PARENT` escalation, time-travel replay/forking via `get_state_history()`, and runtime dependency injection with `context_schema` + `Runtime[Context]`.

## Learning Objectives

- Pause and resume workflows safely with `interrupt()` without duplicating side effects.
- Compose nested compiled subgraphs and escalate back to a parent graph using `Command.PARENT`.
- Fork an earlier checkpoint to replay execution with modified state.
- Inject immutable dependencies (tenant IDs, feature flags, mock clients) via `context_schema`.

## Prerequisites

- [02 — Intermediate Exercises](../02-intermediate-exercises/README.md)
- [09 — Human-in-the-Loop](../../09-human-in-the-loop/README.md)
- [10 — Multi-Agent Systems](../../10-multi-agent-systems/README.md)
- [12 — Advanced LangGraph](../../12-advanced-langgraph/README.md)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Deep-dive guide to HITL interrupts, subgraphs, time travel, and runtime context |
| [code/01_advanced_solutions.py](./code/01_advanced_solutions.py) | Offline reference solutions for advanced LangGraph patterns |
| [references.md](./references.md) | Verified official docs and v1.0 API notes |

## Run the Example

```bash
python 16-practice-and-assessments/03-advanced-exercises/code/01_advanced_solutions.py
```

## Official Documentation

- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs)
- [Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)

# 02 — Integration Testing

> Part of [14 — Testing & Observability](../README.md).

## Overview

Integration testing exercises a **compiled `StateGraph`** end-to-end with its real edge wiring, state reducers, checkpointer (`InMemorySaver`), `thread_id` scoping, and human-in-the-loop `interrupt` / `Command(resume=...)` flows. Where unit tests prove individual nodes are correct, integration tests prove the **graph topology and state lifecycle** work together as a system.

## Learning Objectives

- Compile graphs with fresh `InMemorySaver` instances per test for complete state isolation.
- Verify multi-turn conversation/workflow state persistence across sequential `invoke` calls on the same `thread_id`.
- Confirm two distinct `thread_id` values sharing one checkpointer never leak state across sessions.
- Test `interrupt(...)` payloads, paused snapshots (`get_state(config).next`), and both approval/rejection `Command(resume=...)` paths.
- Structure async integration tests with `pytest-asyncio` and `ainvoke` / `astream`.

## Prerequisites

- Completion of [01 — Unit Testing](../01-unit-testing/README.md).
- Familiarity with `InMemorySaver`, `RunnableConfig` (`configurable.thread_id`), `interrupt`, and `Command`.

## Concepts Covered

- Full `StateGraph` compilation with `InMemorySaver`
- Test fixture isolation patterns (fresh checkpointer per test)
- Thread scoping and cross-thread leak verification
- Pause/inspect/resume assertions for `interrupt()` workflows
- Verifying reducer accumulation across multi-step super-steps
- Async execution testing with `pytest-asyncio`

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Detailed 19-section guide covering compiled-graph, checkpoint, and interrupt testing |
| [code/01_integration_testing.py](./code/01_integration_testing.py) | Runnable offline integration tests with `InMemorySaver`, `interrupt`, and `Command(resume=...)` |
| [references.md](./references.md) | Curated official LangGraph testing, persistence, and API migration notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) focusing on super-step state persistence and interrupt semantics.
2. Run [code/01_integration_testing.py](./code/01_integration_testing.py) to observe auto-approve, pause/resume, and thread isolation checks.
3. Review [references.md](./references.md) for current `InMemorySaver` and `Command` guidance.

## Running the Example

```bash
python 14-testing-and-observability/02-integration-testing/code/01_integration_testing.py
```

Or run with `pytest`:

```bash
pytest 14-testing-and-observability/02-integration-testing/code/01_integration_testing.py
```

## Expected Outcomes

- You can write deterministic end-to-end tests covering checkpoints, multi-turn threads, and HITL resume branches without external databases or API keys.

## Official Documentation

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangGraph Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

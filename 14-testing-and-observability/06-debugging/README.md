# 06 — Debugging

> Part of [14 — Testing & Observability](../README.md).

## Overview

Debugging stateful, cyclic workflows requires more than `print()` statements. LangGraph exposes first-class introspection primitives—`stream_mode="debug"`, `get_state(config)`, `get_state_history(config)`, checkpoint replay, and `update_state` forking—so you can pinpoint the exact super-step where state diverged, inspect pending tasks, and test hypothetical fixes without re-running expensive upstream steps.

## Learning Objectives

- Capture detailed `task` and `task_result` execution events using `stream_mode="debug"`.
- Read current and historical state snapshots with `get_state()` and `get_state_history()`.
- Replay execution from any historical checkpoint by passing its `config` (`checkpoint_id`) into `invoke(None, config=...)`.
- Fork a new timeline safely using `update_state(checkpoint_config, patch)` without corrupting the original history.
- Diagnose common failure modes: infinite cycles, missing reducer annotations, stale checkpoints, and silent exception swallowing.

## Prerequisites

- Completion of [02 — Integration Testing](../02-integration-testing/README.md) and [05 — LangSmith Tracing](../05-langsmith-tracing/README.md).
- Understanding of `InMemorySaver` and `thread_id` / `checkpoint_id` addressing.

## Concepts Covered

- Structured event streams: `"values"` vs. `"updates"` vs. `"debug"`
- Inspecting `StateSnapshot` fields (`values`, `next`, `config`, `metadata`, `tasks`)
- Navigating newest-to-oldest checkpoint history
- Replaying vs. forking timelines with `update_state`
- Using `as_node` to steer subsequent graph execution after manual state edits
- Debugging workflows inside LangGraph Studio and local scripts

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Detailed 19-section guide covering debug streaming, snapshots, replay, and forking |
| [code/01_debugging.py](./code/01_debugging.py) | Runnable offline demo of `stream_mode="debug"`, `get_state_history`, and state forking |
| [references.md](./references.md) | Official LangGraph time-travel and observability docs plus API notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to build a systematic LangGraph debugging workflow.
2. Run [code/01_debugging.py](./code/01_debugging.py) to observe debug events and time-travel branching.
3. Consult [references.md](./references.md) for official time-travel and debugging API documentation.

## Running the Example

```bash
python 14-testing-and-observability/06-debugging/code/01_debugging.py
```

Or run with `pytest`:

```bash
pytest 14-testing-and-observability/06-debugging/code/01_debugging.py
```

## Expected Outcomes

- You can isolate bugs in complex cyclic graphs quickly using debug event logs, snapshot inspection, and non-destructive time-travel replay.

## Official Documentation

- [LangGraph Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

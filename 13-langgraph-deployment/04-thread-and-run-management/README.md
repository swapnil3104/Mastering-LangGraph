# 04 — Thread and Run Management

> Part of [13 — LangGraph Deployment](../README.md).

## Overview

In production agent systems, users rarely wait politely for one request to finish before sending another, workflows pause for hours awaiting human approval, and scheduled agents run unattended overnight. **Thread and Run Management** in LangGraph Server governs conversation **threads**, immutable **checkpoints**, time-travel **state edits/forks**, **run lifecycles**, **double-texting strategies** (`reject`, `enqueue`, `interrupt`, `rollback`), and **cron jobs**.

## Learning Objectives

- Manage thread lifecycles (`idle`, `busy`, `interrupted`, `error`), metadata, and checkpoint history via `langgraph-sdk`.
- Perform safe time-travel replay and state forking with `threads.update_state(..., as_node=...)`.
- Orchestrate background, streaming, wait, and stateless runs, plus cancellation (`interrupt` vs. `rollback`) and webhooks.
- Choose the correct `multitask_strategy` (`reject`, `enqueue`, `interrupt`, `rollback`) for concurrent messages ("double-texting").
- Schedule recurring stateful or stateless jobs using `client.crons`.

## Prerequisites

- Completion of [02-langgraph-api](../02-langgraph-api/README.md) and [03-assistant-management](../03-assistant-management/README.md).
- Familiarity with checkpoints, `interrupt()`, and `Command(resume=...)` from earlier modules.

## Concepts Covered

- Thread states (`idle`, `busy`, `interrupted`, `error`) and checkpoint lineage
- Time travel: inspecting `get_history()`, replaying from a `checkpoint_id`, and forking via `update_state()`
- Run lifecycle states (`pending`, `running`, `success`, `error`, `timeout`, `interrupted`)
- Double-texting policies: `reject`, `enqueue`, `interrupt`, `rollback`
- `on_completion` (`"delete"` vs. `"keep"`) and `on_disconnect` (`"cancel"` vs. `"continue"`)
- Human-in-the-loop resume via `command={"resume": ...}`
- Cron schedules (stateless `crons.create` vs. stateful `crons.create_for_thread`) and `after_seconds` delayed runs

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering threads, checkpoints, runs, double-texting, crons, and interview Q&As |
| [code/01_thread_and_run_management.py](./code/01_thread_and_run_management.py) | Runnable offline thread/checkpoint/run orchestrator demonstrating all 4 `multitask_strategy` policies, forking, interrupt/resume, and cron parsing |
| [references.md](./references.md) | Curated official docs, API references, and Current (`>=1.0.0`) vs. Deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to master thread/run state machines and the four `multitask_strategy` modes.
2. Run the offline thread & run simulator:
   ```bash
   python code/01_thread_and_run_management.py
   ```
3. Study the time-travel fork, interrupt/resume, and cron scheduling code in sections 8–10 of `notes.md`.
4. Review [references.md](./references.md) and proceed to [05-docker-integration](../05-docker-integration/README.md).

## Expected Outcomes

After completing this lesson, you will be able to:

- Handle concurrent user messages predictably without corrupting thread checkpoints.
- Recover, inspect, and fork failed or interrupted threads in production.
- Schedule delayed and recurring agent runs cleanly with webhooks and cancellation semantics.

## Official Documentation

- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

# 06 — Resuming Execution

> Part of [09 — Human-in-the-Loop](../README.md).

## Overview

Pausing a graph is only half the story—production systems spend most of their complexity **resuming** paused threads reliably across restarts, workers, users, and parallel branches. This lesson unifies every LangGraph resumption mechanism: `Command(resume=...)`, `graph.invoke(None, config)`, parallel ID-mapped resumes, `thread_id` lifecycle & handoffs across separate graph instances sharing a checkpointer, streaming across pause/resume boundaries, and safe replay from historical checkpoints.

## Learning Objectives

- Select the right resume call for every pause type (dynamic `interrupt()`, parallel interrupts, static breakpoints, `update_state()`, crash recovery).
- Reconstruct pending state and resume from a *brand-new* compiled graph instance sharing the same checkpointer (simulating a process restart).
- Stream execution updates cleanly across interrupt and resume boundaries using `stream_mode="updates"`.
- Isolate concurrent user sessions safely by `thread_id` and prevent unauthorized or stale double-resumes.
- Distinguish between replaying a historical checkpoint (`invoke(None, old_cfg)`) vs starting fresh input.

## Prerequisites

- [01 — Human-in-the-Loop Fundamentals](../01-human-in-the-loop-fundamentals/README.md) through [05 — State Modification](../05-state-modification/README.md).

## Concepts Covered

- Resume matrix: `Command(resume=val)` vs `Command(resume={id: val})` vs `invoke(None, config)`
- Process handoff: rebuilding a graph instance around the same checkpointer + `thread_id`
- Checking whether a thread is paused (`snapshot.next` and `snapshot.interrupts`) before resuming
- Streaming updates across pause/resume boundaries
- Idempotency checks to survive double-clicks / duplicate resume requests
- Swapping `InMemorySaver` for `SqliteSaver` / `PostgresSaver` in production

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering every resumption path, cross-process handoffs, streaming, double-resume guards, diagrams, and Q&As |
| [code/01_resuming_execution.py](./code/01_resuming_execution.py) | Runnable offline demo: simulated restart handoff, `stream_mode="updates"` across pause/resume, parallel ID resume, static recovery via `invoke(None, config)`, and checkpoint replay |
| [references.md](./references.md) | Official LangGraph docs and Current (`>=1.0.0`) vs Deprecated API guide |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) and memorize the *Resume Decision Matrix*.
2. Run [code/01_resuming_execution.py](./code/01_resuming_execution.py) to observe cross-instance resumption and streaming output.
4. Finish the module with [07 — Real-World Examples](../07-real-world-examples/README.md).

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 09-human-in-the-loop/06-resuming-execution/code/01_resuming_execution.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Write a helper `get_thread_status(graph, thread_id)` returning `"running/paused"`, `"completed"`, or `"not_found"`.
- **Intermediate:** Guard a resume API helper against duplicate submissions (idempotent check when `state.interrupts` is already empty).
- **Advanced:** Demonstrate swapping `InMemorySaver` with `SqliteSaver` (if `langgraph-checkpoint-sqlite` is installed) or a serialized checkpoint wrapper to survive an actual process exit.

After this lesson, you will be able to wire LangGraph HITL workflows seamlessly into REST APIs, queues, and background workers.

## Official Documentation Links

- [LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [LangGraph Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)

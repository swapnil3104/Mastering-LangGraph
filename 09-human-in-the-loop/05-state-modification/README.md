# 05 — State Modification

> Part of [09 — Human-in-the-Loop](../README.md).

## Overview

Sometimes humans need more than approve/reject buttons—they need to **inspect**, **correct**, or **rewind** a graph's persisted state directly. LangGraph exposes first-class APIs for this: `get_state(config)`, `get_state_history(config)`, and `update_state(config, values, as_node=...)`. Mastering these APIs lets you patch paused states out of band, honor reducer semantics, steer which node runs next, and fork from historical checkpoints (time travel).

## Learning Objectives

- Inspect current and historical checkpoints using `get_state()` and `get_state_history()`.
- Read `StateSnapshot` fields (`.values`, `.next`, `.interrupts`, `.config`, `.metadata`, `.tasks`).
- Modify state cleanly with `update_state(config, values, as_node=...)` while respecting reducers.
- Choose between **in-node editing** (`interrupt()` + `Command(resume=...)`) and **out-of-band editing** (`update_state()`).
- Fork execution safely from an earlier `checkpoint_id` without overwriting original history.

## Prerequisites

- [01 — Human-in-the-Loop Fundamentals](../01-human-in-the-loop-fundamentals/README.md) and [02 — Interrupts](../02-interrupts/README.md).
- Familiarity with `Annotated[..., operator.add]` reducers and checkpoints from [08 — Memory and Persistence](../../08-memory-and-persistence/README.md).

## Concepts Covered

- `StateSnapshot` inspection anatomy
- `update_state()` semantics and reducer interactions (overwrite vs append)
- `as_node` parameter: controlling outgoing edges and bypassing nodes
- In-node edits (`Command(resume=...)`) vs out-of-band edits (`update_state()`)
- Checkpoint history traversal and non-destructive time-travel forking

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section deep dive into `get_state`, `get_state_history`, `update_state`, `as_node`, reducers, and time travel |
| [code/01_state_modification.py](./code/01_state_modification.py) | Runnable offline demo of out-of-band `update_state(..., as_node=...)`, history inspection, time-travel fork, and in-node `Command(resume=...)` editing |
| [references.md](./references.md) | Official LangGraph docs and Current (`>=1.0.0`) vs Deprecated API guide |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) carefully, especially the reducer and `as_node` sections.
2. Run [code/01_state_modification.py](./code/01_state_modification.py) to compare out-of-band `update_state()` vs in-node `Command(resume=...)` edits.
4. Move to [06 — Resuming Execution](../06-resuming-execution/README.md).

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 09-human-in-the-loop/05-state-modification/code/01_state_modification.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Inspect a paused snapshot and assert every key field (`.values`, `.next`, `.config["configurable"]["checkpoint_id"]`).
- **Intermediate:** Fork from an earlier checkpoint in `get_state_history()` with an alternate recipient and prove both histories coexist independently.
- **Advanced:** Demonstrate why `update_state()` on a reducer field appends instead of overwriting—and build a safe custom replacement reducer if overwrite semantics are needed.

After this lesson, you will be able to debug, edit, and replay LangGraph states safely without corrupting audit history.

## Official Documentation Links

- [LangGraph Time Travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

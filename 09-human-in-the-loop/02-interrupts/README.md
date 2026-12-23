# 02 — Interrupts

> Part of [09 — Human-in-the-Loop](../README.md).

## Overview

Interrupts are the core runtime mechanism that pauses LangGraph execution mid-flight and hands control back to an external caller. This lesson goes deep into **dynamic `interrupt(payload)`** internals, **static compile-time breakpoints (`interrupt_before` / `interrupt_after`)**, **node replay from line 1**, **call-order matching** for multiple sequential interrupts, and **parallel interrupts** addressed by `interrupt.id`.

## Learning Objectives

- Explain how `interrupt()` raises `GraphInterrupt`, checkpoints state, and surfaces `Interrupt(id, value)`.
- Choose accurately between dynamic `interrupt()` and static `interrupt_before` / `interrupt_after`.
- Safely write nodes containing multiple sequential `interrupt()` calls without breaking index matching.
- Handle concurrent parallel interrupts across fan-out branches using `Command(resume={interrupt_id: value})`.
- Prevent side-effect duplication and `except Exception:` swallowing bugs.

## Prerequisites

- [01 — Human-in-the-Loop Fundamentals](../01-human-in-the-loop-fundamentals/README.md).
- Basic familiarity with fan-out / parallel branches and reducers in `StateGraph`.
- Python 3.10+ with `langgraph>=1.0.0` (no LLM API keys required).

## Concepts Covered

- Dynamic `interrupt()` vs static `interrupt_before` / `interrupt_after`
- `GraphInterrupt` control-flow signal and Pregel checkpointing
- Node re-execution from line 1 and idempotency rules
- Positional call-order matching across multiple `interrupt()` calls in a single node
- Parallel branch interrupts and `Command(resume={id: value})`
- JSON-serializability requirements for interrupt payloads and resume values

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Complete 19-section deep dive into interrupt internals, call-order rules, parallel IDs, diagrams, and Q&As |
| [code/01_interrupts.py](./code/01_interrupts.py) | Runnable offline demo of sequential multi-`interrupt()` calls, parallel fan-out interrupts, and idempotent side effects |
| [references.md](./references.md) | Official docs and Current (`>=1.0.0`) vs Deprecated API table |

## Practical Learning Sequence

1. Read [notes.md](./notes.md), paying special attention to *How It Works Internally* and *Common Mistakes*.
2. Walk through and run [code/01_interrupts.py](./code/01_interrupts.py) to observe both sequential and parallel interrupts.
4. Continue to [03 — Approval Workflows](../03-approval-workflows/README.md).

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 09-human-in-the-loop/02-interrupts/code/01_interrupts.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add input validation and a loop around a dynamic `interrupt()` until a valid answer is provided.
- **Intermediate:** Reproduce and fix the conditional-skip bug with two sequential `interrupt()` calls in one node.
- **Advanced:** Build a 3-branch parallel review workflow that resumes interrupts individually and verifies `.interrupts` shrinks properly.

You will leave this lesson able to debug any interrupt pause/resume edge case confidently.

## Official Documentation Links

- [LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

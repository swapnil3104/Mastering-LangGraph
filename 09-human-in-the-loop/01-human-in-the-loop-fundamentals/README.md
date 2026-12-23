# 01 — Human-in-the-Loop Fundamentals

> Part of [09 — Human-in-the-Loop](../README.md).

## Overview

Human-in-the-Loop (HITL) turns an autonomous LangGraph workflow into a collaborative, auditable system that pauses safely before risky or ambiguous actions and resumes cleanly once a human supplies a decision, edit, or clarification. This lesson establishes the conceptual foundation, architectural mental model, and minimal end-to-end `interrupt()` + `Command(resume=...)` pattern.

## Learning Objectives

- Distinguish between **Human-in-the-Loop**, **Human-on-the-Loop**, and **Human-above-the-Loop** oversight models.
- Identify the four canonical HITL patterns: approve/reject, review/edit, human clarification, and feedback/escalation.
- Explain why a checkpointer and `thread_id` are mandatory for pausing and resuming graphs.
- Implement a minimal offline HITL workflow using `interrupt()`, `Command(resume=...)`, and `InMemorySaver`.

## Prerequisites

- Understanding of `StateGraph`, `TypedDict`, edges, and conditional routing.
- Familiarity with checkpointers and `thread_id` from [08 — Memory and Persistence](../../08-memory-and-persistence/README.md).
- Python 3.10+ with `langgraph>=1.0.0` (no LLM API keys required for the offline example).

## Concepts Covered

- Why probabilistic AI workflows require deterministic human checkpoints
- Oversight spectrum and risk-based automation thresholds
- Checkpointing, `thread_id`, and node re-execution on resume
- Minimal `interrupt()` / `Command(resume=...)` lifecycle and `Interrupt` payload structure
- Side-effect safety and idempotency basics

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Detailed 19-section guide covering HITL fundamentals, internals, diagrams, APIs, pitfalls, and interview Q&As |
| [code/01_human_in_the_loop_fundamentals.py](./code/01_human_in_the_loop_fundamentals.py) | Runnable offline expense-report triage example demonstrating `interrupt()`, `Command(resume=...)`, and `InMemorySaver` |
| [references.md](./references.md) | Curated official docs and Current (`>=1.0.0`) vs Deprecated API guidance |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to build the mental model (focus on *How It Works Internally* and *Common Mistakes*).
2. Study and run [code/01_human_in_the_loop_fundamentals.py](./code/01_human_in_the_loop_fundamentals.py).
4. Review [references.md](./references.md) and proceed to [02 — Interrupts](../02-interrupts/README.md).

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 09-human-in-the-loop/01-human-in-the-loop-fundamentals/code/01_human_in_the_loop_fundamentals.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add an escalation tier and reviewer note validation to the expense triage graph.
- **Intermediate:** Support multi-thread isolation for concurrent submissions paused at the same time.
- **Advanced:** Add an idempotent audit-ledger check to prove duplicate execution never occurs on node replay.

After finishing, you will be able to design clean HITL checkpoints that survive pauses and restarts without losing state or duplicating actions.

## Official Documentation Links

- [LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)

# 01 — Runtime and Execution

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

This topic examines **how a compiled LangGraph graph actually executes**. Beneath the declarative `StateGraph` builder lies the **Pregel bulk-synchronous parallel (BSP) runtime**, which orchestrates nodes in discrete **supersteps**, manages state via typed **channels**, enforces a `recursion_limit`, and writes checkpoints at step boundaries.

## Learning Objectives

- Explain the three phases of every Pregel superstep (**plan → execute → update**).
- Distinguish **channels** (`LastValue`, `BinaryOperatorAggregate`, `Topic`, ephemeral values) from user-facing `TypedDict` state keys.
- Inspect execution metadata (`step`, `writes`, `next`, `tasks`) using `InMemorySaver` and `stream_mode="debug"`.
- Control runaway cycles with `recursion_limit` and handle `GraphRecursionError` cleanly.

## Prerequisites

- Basic familiarity with `StateGraph`, `START`, `END`, and `compile()`.
- Understanding of Python `TypedDict` and `Annotated` reducers.

## Concepts Covered

- CompiledGraph (`Pregel`) execution model
- Supersteps, barriers, and deterministic commit semantics
- Channel updates and visibility rules within vs. across supersteps
- `recursion_limit`, `RunnableConfig`, and `GraphRecursionError`
- Step-by-step inspection with `get_state` and `get_state_history`

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Deep-dive notes on the Pregel runtime, supersteps, channels, diagrams, and interview Q&As |
| [code/01_runtime_and_execution.py](./code/01_runtime_and_execution.py) | Runnable offline demo tracing supersteps, parallel visibility, and `recursion_limit` |
| [references.md](./references.md) | Curated official docs and LangGraph `>=1.0.0` vs. deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on the superstep lifecycle diagram.
2. Run the offline example:
   ```bash
   python code/01_runtime_and_execution.py
   ```
3. Review [references.md](./references.md) for current API signatures.

## Exercises Overview & Expected Outcomes

- **Beginner:** Instrument a linear 3-node graph and assert exact step counts from state history.
- **Intermediate:** Build a diamond fan-out/fan-in graph proving sibling nodes cannot see each other's writes until the next superstep.
- **Advanced:** Add a bounded iterative refinement loop with `recursion_limit` guardrails and graceful fallback handling.

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

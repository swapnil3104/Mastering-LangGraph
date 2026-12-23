# 07 — Agent Execution

> Part of [07 — Building AI Agents](../README.md).

## Overview

A clever plan is worthless if execution falls apart on the first flaky network call, timeout, or duplicate write. **Agent Execution** covers the engineering mechanics that make step and tool execution reliable in production: **retry policies**, **idempotency keys**, **partial failure handling**, **node-level `RetryPolicy`**, and **structured execution ledgers**.

## Learning Objectives

- Distinguish **transient failures** (retryable) from **permanent failures** (fail fast / skip / escalate).
- Apply LangGraph's built-in `RetryPolicy` on nodes as well as step-level retry tracking.
- Guarantee **idempotent** execution so retries never duplicate side effects (double emails, double charges).
- Surface **partial completion status** clearly when one step fails inside a multi-step batch.

## Prerequisites

- [03 — Tool-Using Agent](../03-tool-using-agent/README.md)
- [06 — Agent Planning](../06-agent-planning/README.md)
- Python 3.10+ and `langgraph>=1.0.0`

## Concepts Covered

- `langgraph.types.RetryPolicy` for node-level retries
- Transient vs. permanent error classification
- Idempotency keys & deduplication ledger
- Partial failure tolerance & graceful degradation
- Timeout and blast-radius controls

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide to resilient agent execution, retries, idempotency, and Q&A |
| [code/01_agent_execution.py](./code/01_agent_execution.py) | Offline step executor with retries, idempotency ledger, and partial failure reporting |
| [references.md](./references.md) | Official LangGraph docs and reliability references |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to understand retry semantics and idempotency.
2. Run [code/01_agent_execution.py](./code/01_agent_execution.py) to observe transient retry recovery, idempotent replay skipping, and permanent failure isolation.

## Running the Example

```bash
python code/01_agent_execution.py
```

*(Requires `langgraph>=1.0.0`. Runs completely offline with zero API keys.)*

## Exercises Overview & Expected Outcomes

- **Beginner:** Classify 5 realistic tool exceptions as retryable vs. non-retryable.
- **Intermediate:** Configure `RetryPolicy(max_attempts=3)` directly on a LangGraph node and verify attempt count.
- **Advanced:** Add a compensation/rollback step for previously succeeded write steps when a later critical step fails.

## Official Documentation

- [LangGraph Graph API (`RetryPolicy`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)

# 08 — Retries and Timeouts

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

Transient failures (HTTP 429 rate limits, brief socket drops, temporary lock contention) should be retried automatically with **exponential backoff and jitter**—while permanent errors (validation bugs, 400 Bad Request, auth failures) must fail immediately. Pairing **`RetryPolicy`**, **`CachePolicy`**, and explicit **per-node timeout guards** keeps LangGraph workflows resilient, fast, and cost-efficient.

## Learning Objectives

- Configure **`RetryPolicy`** (`initial_interval`, `backoff_factor`, `max_interval`, `max_attempts`, `jitter`, `retry_on`) on `add_node(...)`.
- Restrict retries strictly to transient exception classes using `retry_on`.
- Enforce **bounded timeouts** in sync and async nodes (e.g., `asyncio.wait_for` / `ThreadPoolExecutor` timeout).
- Combine retries with **`CachePolicy`** + `InMemoryCache` to avoid re-paying for successful deterministic steps.

## Prerequisites

- Familiarity with `StateGraph.add_node` and `compile()`.
- Basic understanding of exponential backoff, jitter, and idempotency.

## Concepts Covered

- `RetryPolicy` (`from langgraph.types import RetryPolicy`)
- Default vs. custom `retry_on` predicates/exception tuples
- Exponential backoff, capping (`max_interval`), and jitter to avoid thundering herds
- `CachePolicy` (`from langgraph.types import CachePolicy`) and `InMemoryCache`
- Async/sync timeout guards and interaction between retries and timeouts

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Deep-dive notes on `RetryPolicy`, `CachePolicy`, backoff/jitter math, timeout guards, diagrams, and interview Q&As |
| [code/01_retries_and_timeouts.py](./code/01_retries_and_timeouts.py) | Runnable offline demo testing selective `RetryPolicy`, non-retryable fail-fast, `CachePolicy` hits, and `asyncio.wait_for` timeout |
| [references.md](./references.md) | Curated official docs and LangGraph `>=1.0.0` retry/cache API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on retry backoff parameters and why `retry_on` matters.
2. Run the offline example:
   ```bash
   python code/01_retries_and_timeouts.py
   ```
3. Verify transient errors succeed on attempt 3, permanent `ValueError` fails on attempt 1, cached nodes execute once across repeated inputs, and slow async calls abort cleanly via timeout.
4. Review [references.md](./references.md) for current `langgraph.types` signatures.

## Expected Outcomes

After completing this topic, you can harden any LangGraph node against flaky networks, rate-limit spikes, slow hanging calls, and redundant computation.

## Official Documentation

- [Use Graph API — Node Policies](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

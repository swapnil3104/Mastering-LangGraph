# 08 — Error Handling

> Part of [05 — LLM Integration](../README.md).

## Overview

In production, LLM APIs **will** fail: HTTP `429` rate limits, `503` provider outages, request timeouts, network resets, truncated JSON, and validation errors. Resilient LangGraph systems isolate transient errors with `RetryPolicy` and exponential backoff, differentiate retryable from permanent errors, fail over gracefully with `with_fallbacks()`, and protect downstream traffic with circuit breakers.

## Learning Objectives

- Distinguish retryable transient errors (`429`, `500/503`, timeouts) from permanent errors (`400`, `401`, invalid schema).
- Configure node-level retries using LangGraph's native `RetryPolicy`.
- Chain backup models and backup providers via `model.with_fallbacks([...])`.
- Add explicit timeouts, exponential backoff with jitter, and bounded structured-output repair loops.
- Implement a lightweight circuit breaker / degraded fallback node so outages fail fast instead of cascading.

## Prerequisites

- Completion of [04 — Structured Output](../04-structured-output/README.md) and [07 — Model Providers](../07-model-providers/README.md).
- Basic familiarity with Python exceptions and HTTP status codes.

## Concepts Covered

- LangGraph `RetryPolicy(initial_interval, backoff_factor, max_interval, max_attempts, jitter, retry_on)`.
- LangChain `Runnable.with_retry()` vs LangGraph `RetryPolicy`.
- `Runnable.with_fallbacks([backup_model, ...])` across models/providers.
- Idempotency & side-effect safety when retrying nodes.
- Error classification, degraded-mode responses, and circuit-breaker state transitions (`closed` → `open` → `half-open`).

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | 19-section guide covering retry taxonomy, Mermaid resilience flow, and interview Q&A |
| [code/01_error_handling.py](./code/01_error_handling.py) | Offline-runnable LangGraph demonstrating `RetryPolicy`, `with_fallbacks()`, permanent-error skipping, and graceful degradation |
| [references.md](./references.md) | Official docs and Current vs Deprecated API table |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md), paying special attention to retryable vs non-retryable errors.
2. Run [code/01_error_handling.py](./code/01_error_handling.py) to watch retries, fallbacks, and degraded handling in action.
4. Review [references.md](./references.md) and move to [06 — Tools and Tool Calling](../../06-tools-and-tool-calling/README.md).

## Running the Example

```bash
# Optional: install dependencies to execute live against LangGraph
pip install "langgraph>=1.0.0" "langchain>=1.0.0" "langchain-core>=1.0.0"

# Runs offline with fault-injecting mock chat models by default
python code/01_error_handling.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Write an `is_retryable_error(exc: Exception) -> bool` classifier covering `429`, `5xx`, `TimeoutError`, `400`, and `401`.
- **Intermediate:** Configure `RetryPolicy` on a flaky LangGraph node and prove via attempt counters that permanent errors fail immediately without wasting retries.
- **Advanced:** Build a `CircuitBreaker` guard wrapping a primary model so 3 consecutive failures trip the circuit `"open"` and route directly to the fallback model.

Outcome: Your LangGraph applications survive real-world provider flakiness predictably, safely, and with clear observability.

## Official Documentation

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

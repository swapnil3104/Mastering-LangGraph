# 07 — Fault Tolerance

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

Distributed tools, LLM APIs, and third-party services *will* fail in production. **Fault tolerance** ensures a single broken tool, rate-limited provider, or malformed model output degrades gracefully instead of crashing the entire workflow—using **structured error state**, **fallback routing (`Command`)**, **circuit-breaker guards**, **bulkhead isolation**, and **partial-failure checkpoint recovery**.

## Learning Objectives

- Distinguish **transient/recoverable failures** (retryable) from **domain/permanent failures** (fallback or human escalation) and **unhandled bugs** (bubble up).
- Capture typed error metadata in state and route cleanly to degraded or fallback branches via `Command`.
- Implement a lightweight **circuit breaker** pattern to stop hammering a failing dependency.
- Recover partial progress from a checkpointer after an unhandled crash without losing completed sibling work.

## Prerequisites

- Familiarity with `Command` dynamic routing ([03 — Dynamic Routing](../03-dynamic-routing/README.md)).
- Understanding of checkpoints and superstep commit boundaries ([01 — Runtime and Execution](../01-runtime-and-execution/README.md)).

## Concepts Covered

- Failure taxonomy: transient vs. semantic vs. fatal
- Graceful degradation & fallback model/tool chains
- Structured error state with reducers
- Circuit-breaker state transitions (`closed → open → half-open`)
- Checkpoint pending-write recovery vs. bare `try/except` swallowing

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive notes on fault tolerance, fallback chains, circuit breakers, Mermaid diagrams, and interview Q&As |
| [code/01_fault_tolerance.py](./code/01_fault_tolerance.py) | Runnable offline demo of primary-to-fallback routing, error accumulation, and circuit-breaker protection |
| [references.md](./references.md) | Curated official docs and LangGraph `>=1.0.0` resilience API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md), especially the failure-handling taxonomy table.
2. Run the offline example:
   ```bash
   python code/01_fault_tolerance.py
   ```
3. Trace how the graph degrades smoothly to a fallback source when primary fails and trips the circuit breaker after consecutive errors.
4. Review [references.md](./references.md) for current docs links.

## Expected Outcomes

After completing this topic, you can design LangGraph workflows that remain available and auditable under partial outages, bad inputs, and flaky external dependencies.

## Official Documentation

- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

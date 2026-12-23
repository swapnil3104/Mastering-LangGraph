# 08 — Performance Monitoring

> Part of [14 — Testing & Observability](../README.md).

## Overview

Even an accurate LangGraph agent fails in production if it breaches latency SLAs, balloons token budgets, or triggers runaway model costs. **Performance monitoring** instruments node-level execution times, tracks input/output token consumption and estimated USD cost per run, monitors tail latencies (`p50`/`p95`/`p99`), and enforces hard budget alerts and regression limits.

## Learning Objectives

- Measure node-level and total graph execution latency accurately with `time.perf_counter`.
- Compute per-run token totals and USD cost estimates from model pricing tables.
- Track tail latencies (`p50`, `p95`, `p99`) instead of misleading averages.
- Enforce automated token, cost, and latency budget assertions inside tests and runtime guards.
- Identify LangGraph optimization levers (parallel fan-out, caching, model tiering, context trimming).

## Prerequisites

- Completion of [05 — LangSmith Tracing](../05-langsmith-tracing/README.md).
- Basic familiarity with percentiles, SLIs/SLOs, and LLM token pricing models.

## Concepts Covered

- TTFT (Time to First Token), end-to-end latency, and per-node breakdowns
- Percentile metrics (`p50`, `p95`, `p99`) vs. mean latency
- Token accounting (`input_tokens`, `output_tokens`, cached tokens, total cost)
- Telemetry collection via nodes vs. `BaseCallbackHandler` / LangSmith metrics
- Budget alerts, circuit breakers, and cost-regression CI checks
- Mitigating latency bottlenecks in multi-node workflows

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Detailed 19-section guide covering latency, token accounting, p95 SLAs, and optimization |
| [code/01_performance_monitoring.py](./code/01_performance_monitoring.py) | Runnable offline node timer, token/cost calculator, p95 tracker, and budget assertions |
| [references.md](./references.md) | Official LangSmith observability and LangGraph docs plus Current vs Deprecated notes |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to define meaningful SLIs and cost budgets for agentic systems.
2. Run [code/01_performance_monitoring.py](./code/01_performance_monitoring.py) to inspect per-run telemetry and p95 calculations.
3. Consult [references.md](./references.md) to wire metrics into LangSmith dashboards and alerts.

## Running the Example

```bash
python 14-testing-and-observability/08-performance-monitoring/code/01_performance_monitoring.py
```

Or run with `pytest`:

```bash
pytest 14-testing-and-observability/08-performance-monitoring/code/01_performance_monitoring.py
```

## Expected Outcomes

- You can detect latency spikes and token/cost blowups early, attribute them to specific graph nodes, and enforce predictable SLA budgets.

## Official Documentation

- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

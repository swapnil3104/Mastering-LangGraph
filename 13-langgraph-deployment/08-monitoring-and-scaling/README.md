# 08 — Monitoring and Scaling

> Part of [13 — LangGraph Deployment](../README.md).

## Overview

Once a LangGraph agent is live in production, classical CPU/RAM autoscaling alone falls short: agents are **I/O-bound** (waiting seconds on LLM APIs and tools), **queue-driven** (Redis backlog grows before CPU spikes), and **cost-sensitive** (token surges can blow budgets long before latency breaches). **Monitoring and Scaling** brings together **LangSmith tracing**, structured JSON logging, Prometheus metrics, **SLO error budgets**, **Little's Law capacity planning**, and **queue-depth horizontal autoscaling**.

## Learning Objectives

- Instrument LangGraph services with the three observability pillars: **traces** (LangSmith / OpenTelemetry), **structured logs**, and **metrics** (Prometheus RED + queue depth + token cost).
- Define meaningful agent **SLIs/SLOs** and track **error budgets** and burn-rate alerts.
- Size worker replicas accurately using **Little's Law** ($L = \lambda \cdot W$) for I/O-bound agent runs rather than guessing from CPU %.
- Design **queue-depth-driven autoscaling** (HPA / KEDA) with cooldown stabilization windows and database connection-pool headroom guards.

## Prerequisites

- Completion of [07-production-deployment](../07-production-deployment/README.md).
- Basic understanding of Prometheus/OpenTelemetry metrics, percentiles (`p50`/`p95`/`p99`), and Kubernetes HPA / KEDA concepts.

## Concepts Covered

- LangSmith tracing (`LANGSMITH_TRACING`, run metadata, tags, feedback scores)
- Structured JSON logging correlated by `trace_id`, `thread_id`, `run_id`, and `tenant_id`
- Key agent metrics: TTFB (Time-to-First-Token), run duration, queue depth, active workers, error rate, token spend, checkpoint latency
- SLIs, SLOs, error budgets, and multi-window burn-rate alerting
- Little's Law capacity math and `N_JOBS_PER_WORKER` sizing
- Postgres connection-pool math (`replicas × pool_max <= max_connections`) and PgBouncer
- Queue-depth autoscaling with scale-up/scale-down stabilization windows

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering tracing, logs, metrics, SLOs, Little's Law, autoscaling, and interview Q&As |
| [code/01_monitoring_and_scaling.py](./code/01_monitoring_and_scaling.py) | Runnable offline SLO/error-budget calculator, Little's Law replica sizer, DB pool guard, and queue-depth autoscaler simulator |
| [references.md](./references.md) | Curated official docs, API references, and Current (`>=1.0.0`) vs. Deprecated observability notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to align metrics, SLOs, and queue-driven autoscaling math.
2. Run the offline capacity & autoscaling simulator:
   ```bash
   python code/01_monitoring_and_scaling.py
   ```
3. Study the structured logging, LangSmith metadata tagging, and KEDA/HPA snippets in sections 8–10 of `notes.md`.
4. Review [references.md](./references.md) to complete **Module 13 — LangGraph Deployment**.

## Expected Outcomes

After completing this lesson, you will be able to:

- Diagnose latency, cost, and tool-failure spikes rapidly across correlated logs, metrics, and LangSmith traces.
- Prevent Postgres connection exhaustion when scaling LangGraph Server replicas horizontally.
- Configure predictable, thrash-free queue-depth autoscaling backed by Little's Law calculations.

## Official Documentation

- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

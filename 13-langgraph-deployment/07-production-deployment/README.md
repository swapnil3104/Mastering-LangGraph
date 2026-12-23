# 07 — Production Deployment

> Part of [13 — LangGraph Deployment](../README.md).

## Overview

Shipping a LangGraph agent to real users requires far more than `docker run`. Production systems must survive rolling deployments without dropping SSE streams or corrupting checkpoints, apply PostgreSQL migrations safely, isolate noisy tenants with rate limits, expose accurate liveness and readiness probes, and support automated canary rollouts with instant rollback. **Production Deployment** covers the end-to-end launch and reliability playbook.

## Learning Objectives

- Separate **liveness** (`/ok`) from **readiness** (DB + Redis + migrations + drain flag) probes in Kubernetes/ECS.
- Implement **graceful `SIGTERM` draining** so in-flight graph supersteps finish or checkpoint cleanly before pod termination.
- Coordinate **zero-downtime database migrations** using expand/contract discipline across rolling replicas.
- Design **canary rollout gates** (`error_rate`, `p95_latency`, `rollback_triggers`) and **per-tenant rate limiting** (token bucket / sliding window).
- Choose the right hosting topology: **LangSmith Cloud**, **Hybrid (BYOC)**, or **Self-Hosted Kubernetes/ECS**.

## Prerequisites

- Completion of [04-thread-and-run-management](../04-thread-and-run-management/README.md), [05-docker-integration](../05-docker-integration/README.md), and [06-environment-configuration](../06-environment-configuration/README.md).
- Familiarity with reverse proxies, container orchestrators (Kubernetes/ECS), TLS, and CI/CD pipelines.

## Concepts Covered

- Hosting models: LangSmith Cloud vs. Hybrid (BYOC) vs. Self-Hosted
- Liveness vs. readiness vs. startup probes
- Graceful shutdown lifecycle (`SIGTERM` → fail readiness → drain active runs → close pools)
- Expand/contract PostgreSQL migration safety
- Canary rollout progression (`5% → 25% → 50% → 100%`) with automated rollback criteria
- Per-tenant token-bucket rate limiting and backpressure (`429 Too Many Requests`, `Retry-After`)
- Production go-live checklist (TLS, backups, PITR, RBAC, secrets, alerts, runbooks)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering probes, draining, migrations, canaries, rate limiting, and interview Q&As |
| [code/01_production_deployment.py](./code/01_production_deployment.py) | Runnable offline simulator of probes, `SIGTERM` drain state machine, token-bucket rate limiter, and canary rollout gate |
| [references.md](./references.md) | Curated official docs, API references, and Current (`>=1.0.0`) vs. Deprecated deployment notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to master hosting options, probe semantics, and graceful shutdown order.
2. Run the offline production readiness simulator:
   ```bash
   python code/01_production_deployment.py
   ```
3. Review the Kubernetes probe config, expand/contract migration workflow, and go-live checklist in sections 8–15 of `notes.md`.
4. Review [references.md](./references.md) and finish the module with [08-monitoring-and-scaling](../08-monitoring-and-scaling/README.md).

## Expected Outcomes

After completing this lesson, you will be able to:

- Roll out new agent container versions with zero dropped runs and zero failed readiness checks.
- Protect shared LLM quotas and Postgres capacity with per-tenant rate limits.
- Evaluate whether LangSmith Cloud, Hybrid, or Self-Hosted best fits your security and operational constraints.

## Official Documentation

- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

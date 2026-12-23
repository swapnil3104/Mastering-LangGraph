# 🚀 13 — LangGraph Deployment

> **Status:** ✅ Complete — Production-focused guides, runnable offline examples, and references across all 8 subtopics.

Take stateful LangGraph agents from local notebooks to **resilient, observable, horizontally scalable production services**. This module covers the **LangGraph Server** (part of **LangSmith Deployment**, formerly LangGraph Platform), the **Agent Protocol REST/SSE API**, **assistant versioning**, **thread & run lifecycle orchestration**, **Docker & PostgreSQL integration**, **strict environment configuration**, **production deployment checklists**, and **monitoring & autoscaling**.

> **Note on Runnable Offline Examples:** Every script under `*/code/` is self-contained and runs offline with Python's standard library (zero network calls, API keys, Docker daemon, or `langgraph` installation required), while modeling exact LangGraph `>=1.0.0` / `langgraph-sdk` / `langgraph.json` contracts. All `langgraph` / `langgraph-sdk` CLI and server snippets inside `notes.md` target `langgraph>=1.0.0` and include clearly labeled illustrative outputs.

## 🎯 Learning Objectives

By completing this module, you will be able to:

1. Configure, validate, and run a **LangGraph Server** locally with `langgraph.json`, `langgraph dev`, `langgraph build`, and `langgraph up`.
2. Design and consume **REST + Server-Sent Events (SSE)** endpoints following the **Agent Protocol** with streaming modes (`values`, `updates`, `messages`, `custom`, `events`).
3. Manage immutable **assistant versions**, graph configurations, JSON schemas, and multi-tenant assistant search via `langgraph-sdk`.
4. Orchestrate **threads, checkpoints, time-travel edits, background runs, cron jobs**, and **double-texting strategies** (`reject`, `enqueue`, `interrupt`, `rollback`).
5. Package agents into hardened, multi-stage **Docker images** wired to **PostgreSQL** (checkpointer + store) and **Redis** (task queues & pub/sub).
6. Implement **secret-safe, tier-validated environment configuration** across development, staging, and production.
7. Ship safely with **liveness/readiness probes**, **graceful `SIGTERM` draining**, **database migration gates**, **canary rollouts**, and **tenant rate limiting**.
8. Instrument agents with **LangSmith traces**, structured JSON logs, **Prometheus metrics**, **SLO error budgets**, and **queue-depth autoscaling**.

## 📋 Prerequisites

- **Modules 01–12**, especially:
  - State graphs, reducers, and compilation (`StateGraph`, `.compile()`)
  - Checkpointing and long-term memory (`BaseCheckpointSaver`, `BaseStore`)
  - Human-in-the-loop interrupts (`interrupt()`, `Command(resume=...)`)
  - Async execution, streaming modes, and double-texting concepts from [12-advanced-langgraph](../12-advanced-langgraph/README.md)
- Working familiarity with Python 3.11+, async/await, HTTP/JSON, REST APIs, SSE, and Docker fundamentals.
- Optional for live server labs: `pip install "langgraph>=1.0.0" "langgraph-cli[inmem]" langgraph-sdk`, Docker Desktop/Engine, and a LangSmith API key.

## 🗺️ Production Deployment Topology

```mermaid
flowchart LR
    C["Web / Mobile / SDK Client"] --> GW["API Gateway / TLS / Auth"]
    GW --> API1["LangGraph Server Replica 1"]
    GW --> API2["LangGraph Server Replica N"]
    API1 --> PG[("PostgreSQL (Checkpointer + Store)")]
    API2 --> PG
    API1 --> RD[("Redis (Task Queue + Pub/Sub)")]
    API2 --> RD
    API1 --> W["Background Worker Pool"]
    RD --> W
    W --> PG
    W --> LLM["LLM Providers & MCP Tools"]
    API1 -.-> LS["LangSmith Traces / OTel / Metrics"]
    API2 -.-> LS
    W -.-> LS
```

## 📚 Subtopic Navigation

| # | Subtopic Folder | Focus | Key Artifacts |
| :---: | :--- | :--- | :--- |
| 1 | [01-langgraph-server/](./01-langgraph-server/README.md) | `langgraph.json`, `langgraph dev`/`up`/`build`, Agent Server runtime | [notes.md](./01-langgraph-server/notes.md) • [code](./01-langgraph-server/code/01_langgraph_server.py) • [references](./01-langgraph-server/references.md) |
| 2 | [02-langgraph-api/](./02-langgraph-api/README.md) | Agent Protocol REST & SSE API, streaming frames, auth, pagination | [notes.md](./02-langgraph-api/notes.md) • [code](./02-langgraph-api/code/01_langgraph_api.py) • [references](./02-langgraph-api/references.md) |
| 3 | [03-assistant-management/](./03-assistant-management/README.md) | Assistants, immutable versions, `config`/`context`, schemas | [notes.md](./03-assistant-management/notes.md) • [code](./03-assistant-management/code/01_assistant_management.py) • [references](./03-assistant-management/references.md) |
| 4 | [04-thread-and-run-management/](./04-thread-and-run-management/README.md) | Thread states, checkpoints, runs, `multitask_strategy`, crons | [notes.md](./04-thread-and-run-management/notes.md) • [code](./04-thread-and-run-management/code/01_thread_and_run_management.py) • [references](./04-thread-and-run-management/references.md) |
| 5 | [05-docker-integration/](./05-docker-integration/README.md) | Multi-stage Dockerfiles, `image_distro`, Compose, Postgres & Redis | [notes.md](./05-docker-integration/notes.md) • [code](./05-docker-integration/code/01_docker_integration.py) • [references](./05-docker-integration/references.md) |
| 6 | [06-environment-configuration/](./06-environment-configuration/README.md) | `.env` loading, secret redaction, strict tier validation, rotation | [notes.md](./06-environment-configuration/notes.md) • [code](./06-environment-configuration/code/01_environment_configuration.py) • [references](./06-environment-configuration/references.md) |
| 7 | [07-production-deployment/](./07-production-deployment/README.md) | Probes, graceful `SIGTERM` drain, migrations, canary rollout, rate limits | [notes.md](./07-production-deployment/notes.md) • [code](./07-production-deployment/code/01_production_deployment.py) • [references](./07-production-deployment/references.md) |
| 8 | [08-monitoring-and-scaling/](./08-monitoring-and-scaling/README.md) | LangSmith tracing, structured logs, SLOs, Little's Law, autoscaling | [notes.md](./08-monitoring-and-scaling/notes.md) • [code](./08-monitoring-and-scaling/code/01_monitoring_and_scaling.py) • [references](./08-monitoring-and-scaling/references.md) |

## 🧭 Recommended Learning Sequence

1. **Foundation (`01` → `02`):** Understand how graphs become HTTP/SSE services using `langgraph.json` and the Agent Protocol.
2. **Domain Lifecycle (`03` → `04`):** Master versioned assistants, thread state/checkpoints, streaming vs. background runs, double-texting policies, and crons.
3. **Packaging & Security (`05` → `06`):** Containerize cleanly with PostgreSQL and Redis and lock down secrets and per-environment validation.
4. **Operations & Scale (`07` → `08`):** Ship safely with zero-downtime rollouts, graceful shutdowns, tenant rate limits, tracing, SLOs, and queue-driven autoscaling.

## 🏆 Outcomes

After working through all 8 lessons, code labs, and exercises, you will have a production deployment blueprint covering local dev ergonomics, strict API contracts, durable state management, hardened containers, secret hygiene, safe rollouts, and data-driven capacity planning.

## 📖 Official Documentation & Links

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangSmith Home (Deployments & Studio)](https://docs.langchain.com/langsmith/home)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

---

[Previous: 12-advanced-langgraph](../12-advanced-langgraph/README.md) • [Next: 14-testing-and-observability](../14-testing-and-observability/README.md)

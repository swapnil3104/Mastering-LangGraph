# 05 — Docker Integration

> Part of [13 — LangGraph Deployment](../README.md).

## Overview

While `langgraph dev` is ideal for rapid inner-loop editing, production deployments require immutable, minimal, hardened containers wired to **PostgreSQL** (checkpointer + store) and **Redis** (task queue + streaming pub/sub). **Docker Integration** covers `langgraph build`, `langgraph dockerfile`, `langgraph up`, `image_distro` selection (`wolfi` vs. `debian`), multi-stage Dockerfile hygiene, and local `docker-compose.yml` orchestration.

## Learning Objectives

- Generate and build immutable LangGraph Server images using `langgraph build` and `langgraph dockerfile`.
- Wire the Agent Server container to PostgreSQL (with `pgvector` for semantic store search) and Redis in `docker-compose.yml`.
- Harden containers with minimal base images (`wolfi`), non-root users, `.dockerignore` hygiene, pinned tags, and health checks.
- Diagnose common build and container startup failures (missing system libs, build-context leaks, OOM kills, DB readiness races).

## Prerequisites

- Completion of [01-langgraph-server](../01-langgraph-server/README.md).
- Basic familiarity with Docker images, layers, Docker Compose, PostgreSQL URIs, and Redis URLs.

## Concepts Covered

- `langgraph build` & `langgraph dockerfile` workflows
- `image_distro` (`"wolfi"`, `"bookworm"`, `"debian"`) and `dockerfile_lines`
- Multi-stage builds, non-root `USER`, and `.dockerignore` security hygiene
- Docker Compose topology: `langgraph-api`, `langgraph-postgres`, `langgraph-redis`
- Healthchecks (`depends_on: condition: service_healthy`) and named volumes
- `POSTGRES_URI` and `REDIS_URI` wiring plus optional `pgvector` extension for semantic `BaseStore`

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering image builds, Compose wiring, security hardening, and interview Q&As |
| [code/01_docker_integration.py](./code/01_docker_integration.py) | Runnable offline Dockerfile & Docker Compose generator + security linter (zero Docker daemon required) |
| [references.md](./references.md) | Curated official docs, API references, and Current (`>=1.0.0`) vs. Deprecated API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to understand container architecture and Compose service wiring.
2. Run the offline Dockerfile & Compose linter:
   ```bash
   python code/01_docker_integration.py
   ```
3. Inspect the sample `docker-compose.yml` and `.dockerignore` rules in sections 8–10 of `notes.md`.
4. Review [references.md](./references.md) and proceed to [06-environment-configuration](../06-environment-configuration/README.md).

## Expected Outcomes

After completing this lesson, you will be able to:

- Build small, reproducible, non-root Docker images for LangGraph agents.
- Stand up a production-like local stack (`Server + Postgres + Redis`) with deterministic startup ordering.
- Catch secret leaks, unpinned base images, and missing healthchecks automatically in CI.

## Official Documentation

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

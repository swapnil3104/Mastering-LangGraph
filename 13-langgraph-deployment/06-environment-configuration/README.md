# 06 — Environment Configuration

> Part of [13 — LangGraph Deployment](../README.md).

## Overview

Most production outages and security incidents in AI deployments stem not from model bugs, but from **configuration drift**: a missing API key discovered mid-run, `sslmode=disable` copied into production, secrets accidentally logged in tracebacks, or staging traffic writing to a production LangSmith project. **Environment Configuration** establishes strict, fail-fast, secret-safe settings management across development, staging, and production.

## Learning Objectives

- Separate **config** (non-sensitive behavior toggles) from **secrets** (API keys, DB credentials, signing keys).
- Implement fail-fast, typed environment validation at server startup with tier-specific rules (`development`, `staging`, `production`).
- Prevent secret leakage in logs, stack traces, `langgraph.json`, Git commits, and Docker layers.
- Design clean secret rotation and multi-environment promotion workflows using `.env.example` and cloud secret managers.

## Prerequisites

- Completion of [01-langgraph-server](../01-langgraph-server/README.md) and [05-docker-integration](../05-docker-integration/README.md).
- Familiarity with environment variables, `.env` files, and TLS/SSL basics for PostgreSQL and Redis.

## Concepts Covered

- Twelve-Factor environment configuration and precedence hierarchy
- Core LangGraph & LangSmith environment variables (`LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `POSTGRES_URI`, `REDIS_URI`, `N_JOBS_PER_WORKER`)
- Secret redaction (`repr`/log masking) and `SecretStr`-style encapsulation
- Tier-aware validation (`development` vs. `staging` vs. `production`)
- SSL/TLS enforcement (`sslmode=require` / `rediss://`) in staging & production
- Secret rotation strategies (dual-key overlap, short-lived IAM tokens, vault refresh)

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering env precedence, LangSmith/DB vars, redaction, rotation, and interview Q&As |
| [code/01_environment_configuration.py](./code/01_environment_configuration.py) | Runnable offline `.env` parser, secret-redacting config object, and strict tier validator |
| [references.md](./references.md) | Curated official docs, API references, and Current (`>=1.0.0`) vs. Deprecated env var notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to map standard LangGraph/LangSmith env vars and precedence rules.
2. Run the offline environment validator and redactor:
   ```bash
   python code/01_environment_configuration.py
   ```
3. Audit your own `.env.example` and secret-rotation checklist against sections 9–15 of `notes.md`.
4. Review [references.md](./references.md) and proceed to [07-production-deployment](../07-production-deployment/README.md).

## Expected Outcomes

After completing this lesson, you will be able to:

- Catch missing or unsafe environment variables **at startup** before serving traffic.
- Guarantee secrets are redacted from logs, exceptions, and `repr()` output.
- Migrate seamlessly from legacy `LANGCHAIN_*` variables to current `LANGSMITH_*` variables.

## Official Documentation

- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server)
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

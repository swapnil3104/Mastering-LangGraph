# References — Production Deployment

> Module: **13 — LangGraph Deployment** | Lesson: **07**

## Official Documentation

- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Cloud, Hybrid (BYOC), and Self-Hosted **LangSmith Deployment** architectures.
- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server) — Baseline server endpoints including `/ok` and `/info`.
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Durable PostgreSQL checkpointing and retention planning.
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Telemetry used for canary gating and post-deploy verification.
- [LangChain Academy](https://academy.langchain.com/) — Production rollout and reliability guides.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Graph execution, timeouts, and recursion limits.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Release notes and upgrade guides.

## Current (`>=1.0.0`) vs. Deprecated Terminology & APIs

| Current (`>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| **LangSmith Deployment** (Cloud / Hybrid / Self-Hosted) | *LangGraph Cloud* | Unified deployment offering under LangSmith. |
| Decoupled `/ok` liveness + `/ready` readiness | Single DB-hitting liveness check | Prevents cascade restart storms during DB failovers. |
| Expand/contract pre-deploy migration job | In-pod uncoordinated schema changes | Safe for multi-replica rolling updates. |
| Canary progression with automated metric gates | Big-bang `100%` cutovers | Bounds blast radius of bad prompts or releases. |

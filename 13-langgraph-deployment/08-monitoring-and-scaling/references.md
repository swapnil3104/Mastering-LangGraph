# References — Monitoring and Scaling

> Module: **13 — LangGraph Deployment** | Lesson: **08**

## Official Documentation

- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Distributed tracing, metadata tagging, feedback scores, and monitoring dashboards.
- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Managed autoscaling, deployment metrics, and Studio inspection.
- [LangGraph Local Server Guide](https://docs.langchain.com/oss/python/langgraph/local-server) — Worker concurrency and runtime configuration knobs.
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointer storage and retention sizing considerations.
- [LangChain Academy](https://academy.langchain.com/) — Production observability and evaluation workflows.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Streaming, callbacks, and runtime execution types.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Runtime metrics and deployment release notes.

## Current (`>=1.0.0`) vs. Deprecated Terminology & APIs

| Current (`>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `LANGSMITH_TRACING=true` + `LANGSMITH_PROJECT` | `LANGCHAIN_TRACING_V2` / `LANGCHAIN_PROJECT` | Unified LangSmith observability variables. |
| Queue-depth & oldest-age autoscaling (KEDA/Prometheus) | CPU-only HPA scaling | Matches I/O-bound agent concurrency accurately. |
| Multi-window SLO burn-rate alerting | Single-minute raw error thresholds | Cuts alert fatigue while catching real incidents fast. |
| Low-cardinality metrics + high-cardinality logs/traces | Putting `thread_id`/`user_id` in Prometheus labels | Prevents time-series cardinality explosions. |

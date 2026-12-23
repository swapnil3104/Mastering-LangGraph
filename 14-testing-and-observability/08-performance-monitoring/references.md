# References — Performance Monitoring

## Official Documentation

- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Latency, token usage, cost dashboards, and production trace monitoring.
- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Monitoring alerts, run metrics, and experiment comparisons over time.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Parallel fan-out, caching, and streaming semantics that affect latency.
- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test) — Adding deterministic performance and budget regression checks to CI.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Graph compilation, streaming, and runtime configuration references.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Performance benchmarks and changelog notes.
- [LangChain Academy](https://academy.langchain.com/) — Production readiness lessons covering latency and cost optimization.

## Current (`>=1.0.0`) vs. Deprecated APIs & Environment Variables

| Current (`langsmith` / `langgraph>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `LANGSMITH_TRACING=true` / `LANGSMITH_API_KEY` | `LANGCHAIN_TRACING_V2=true` / `LANGCHAIN_API_KEY` | Modern environment variables for automated latency/token ingestion. |
| `LANGSMITH_PROJECT` / `LANGSMITH_ENDPOINT` | `LANGCHAIN_PROJECT` / `LANGCHAIN_ENDPOINT` | Route staging and production metrics to separate LangSmith projects. |
| `BaseCallbackHandler` (`langchain_core.callbacks`) | Legacy root `langchain.callbacks` imports | Use `langchain_core` for custom telemetry callbacks. |
| `InMemorySaver` | `MemorySaver` | Use canonical class when benchmarking checkpointed workflows locally. |

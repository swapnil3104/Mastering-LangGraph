# References — LangSmith Tracing

## Official Documentation

- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Official guide to tracing setup, `@traceable`, tags, metadata, and run trees.
- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Platform overview covering tracing, monitoring, datasets, and prompt management.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — How LangGraph super-steps emit structured callback and tracing events.
- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test) — Combining automated tests with trace inspection.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `RunnableConfig` and execution configuration references.
- [LangChain Academy](https://academy.langchain.com/) — Guided tutorials on LangSmith tracing and observability workflows.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Callback propagation and trace integration details.

## Current (`>=1.0.0`) vs. Deprecated APIs & Environment Variables

| Current (`langsmith` / `langgraph>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `LANGSMITH_TRACING=true` | `LANGCHAIN_TRACING_V2=true` | Preferred flag to enable tracing automatically across LangGraph/LangChain. |
| `LANGSMITH_API_KEY=<key>` | `LANGCHAIN_API_KEY=<key>` | Preferred API key environment variable. |
| `LANGSMITH_PROJECT=<name>` | `LANGCHAIN_PROJECT=<name>` | Target project name inside LangSmith. |
| `LANGSMITH_ENDPOINT=<url>` | `LANGCHAIN_ENDPOINT=<url>` | Override endpoint for self-hosted or regional LangSmith instances. |
| `@traceable` (`from langsmith import traceable`) | Manual legacy tracer wiring | Clean decorator for tracing arbitrary Python helper functions. |
| `BaseCallbackHandler` (`langchain_core.callbacks`) | Deprecated root imports | Import callback bases from `langchain_core.callbacks`. |

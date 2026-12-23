# References — Evaluation

## Official Documentation

- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Central hub for datasets, experiments, evaluators, and comparison views.
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Exporting real production traces into curated golden evaluation datasets.
- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test) — Combining deterministic tests with higher-level agent evaluations.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Architecture of agent outputs, state, and trajectories to evaluate.
- [LangChain Academy](https://academy.langchain.com/) — Structured evaluation labs covering LLM-as-a-Judge and dataset curation.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Graph invocation interfaces wrapped by target evaluation functions.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Community evaluation patterns and examples.

## Current (`>=1.0.0`) vs. Deprecated APIs & Environment Variables

| Current (`langsmith` / `langgraph>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `client.evaluate(target, data=..., evaluators=...)` | Legacy `run_on_dataset` / `langchain.smith` evaluators | Modern LangSmith SDK evaluation entrypoint. |
| `LANGSMITH_TRACING=true` / `LANGSMITH_API_KEY` | `LANGCHAIN_TRACING_V2=true` / `LANGCHAIN_API_KEY` | Required `LANGSMITH_*` env vars for experiment logging. |
| `LANGSMITH_PROJECT` / `LANGSMITH_ENDPOINT` | `LANGCHAIN_PROJECT` / `LANGCHAIN_ENDPOINT` | Preferred naming across LangSmith SDK and CLI tools. |
| `from langchain.agents import create_agent` | `langgraph.prebuilt.create_react_agent` | Current agent API when benchmarking end-to-end agent targets. |

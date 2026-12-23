# References — Agent Planning

## Official Documentation

- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Official guidance on orchestrator, planning, and agentic workflows.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — State schemas, reducers, `Command`, and `Send`.
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents) — Embedding a bounded executor agent inside a planning graph.
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1) — Current vs. deprecated APIs.
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) — Decomposition, orchestrator-workers, and planning trade-offs.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Community and reference examples.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Deprecated) | Notes |
| :--- | :--- | :--- |
| `StateGraph` + `Command` (+ `create_agent` for sub-executors) | `langgraph.prebuilt.create_react_agent` | Deprecated in LangGraph v1. |

# References — Agent Execution

## Official Documentation

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Node `RetryPolicy`, error handling, and graph runtime semantics.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Durable execution architecture.
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Reliable execution patterns.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `RetryPolicy` and `ToolNode` API details.
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1) — Current LangGraph 1.x APIs.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source and tests for retries and fault handling.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Deprecated) | Notes |
| :--- | :--- | :--- |
| `add_node(..., retry_policy=RetryPolicy(...))` | Unbounded manual `while True` retry loops | Use typed `retry_on=(...)` to avoid retrying permanent errors. |
| `ToolNode(..., handle_tool_errors=...)` | Deprecated `langgraph.prebuilt.create_react_agent` | Pair with `langchain.agents.create_agent` when using prebuilt agents. |

# References — Custom Agent

## Official Documentation

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Custom `StateGraph`, `MessagesState`, reducers, and `Command`.
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents) — Middleware hooks (`PIIMiddleware`, `SummarizationMiddleware`, `ModelCallLimitMiddleware`, `HumanInTheLoopMiddleware`).
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Designing custom agentic topologies.
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1) — Current vs. deprecated agent builders.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `Command`, `StateGraph`, `ToolNode`, and `tools_condition`.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Reference patterns and tests.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Deprecated) | Notes |
| :--- | :--- | :--- |
| `StateGraph` + `Command` + `ToolNode` | Deprecated `langgraph.prebuilt.create_react_agent` | Use custom `StateGraph` for bespoke topology; `create_agent` for standard loops with middleware. |

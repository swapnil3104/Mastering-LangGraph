# References — Tool-Using Agent

## Official Documentation

- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents) — Tool integration, `ToolCallLimitMiddleware`, and `PIIMiddleware`.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Building custom tool loops with `StateGraph`.
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Tool execution patterns and agent design guidance.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `ToolNode`, `tools_condition`, and error handling parameters.
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1) — API stability notes (`ToolNode` remains core; `create_react_agent` deprecated).
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) — Section on tool design (ACI: Agent-Computer Interface).
- [LangChain Academy](https://academy.langchain.com/) — Practical tool-calling labs.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Deprecated) | Notes |
| :--- | :--- | :--- |
| `ToolNode(tools, handle_tool_errors=...)` | Manual try/except boilerplate without `tool_call_id` hygiene | Stable primitive in `langgraph.prebuilt`. |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | Prebuilt agent moved to `langchain.agents` in 1.0. |

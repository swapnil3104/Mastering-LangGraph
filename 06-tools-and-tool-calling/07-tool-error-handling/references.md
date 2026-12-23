# References — Tool Error Handling

## Official Documentation (`>=1.0.0`)

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `ToolNode`, `handle_tool_errors`, `wrap_tool_call`, and `GraphRecursionError`.
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Error recovery, retry policies, and fallback routing.
- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools) — `ToolMessage(status="error")` and tool error handling patterns.
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents) — Error middleware inside `create_agent`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Fault-tolerance and checkpointing fundamentals.
- [LangChain Academy](https://academy.langchain.com/) — Production reliability modules.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of `_default_handle_tool_errors`.

## Current (`>=1.0.0`) vs Deprecated APIs

| Need | Current Recommended API (`>=1.0.0`) | Legacy / Deprecated API |
| :--- | :--- | :--- |
| Tool error interception | `ToolNode(..., handle_tool_errors=...)` | Legacy `AgentExecutor(handle_parsing_errors=...)` |
| Retry/timeout middleware | `ToolNode(..., wrap_tool_call=...)` or node `RetryPolicy` | Unbounded `while True` retry loops |
| High-level agent | `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` (deprecated) |

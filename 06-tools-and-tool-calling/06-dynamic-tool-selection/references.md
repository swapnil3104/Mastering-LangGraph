# References — Dynamic Tool Selection

## Official Documentation (`>=1.0.0`)

- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents) — Dynamic tool selection via `wrap_model_call` middleware in `create_agent`.
- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools) — Tool schemas, metadata, and runtime context.
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Conditional state-driven nodes and `wrap_tool_call`.
- [LangChain MCP Guide](https://docs.langchain.com/oss/python/langchain/mcp) — Filtering and scaling large MCP tool catalogs.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `ToolNode` and `ToolRuntime`.
- [LangChain Academy](https://academy.langchain.com/) — Production agent architecture courses.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source and middleware examples.

## Current (`>=1.0.0`) vs Deprecated APIs

| Use Case | Current Recommended API (`>=1.0.0`) | Legacy / Deprecated API |
| :--- | :--- | :--- |
| Dynamic tool list in prebuilt agent | `create_agent` + `wrap_model_call` middleware | `create_react_agent` (deprecated) |
| Dynamic tool binding in custom graph | `base_llm.bind_tools(select_tools(...))` inside node | Binding all tools statically and relying on prompt warnings |
| Execution-time RBAC guard | `ToolNode(..., wrap_tool_call=rbac_guard)` | Checking permissions only in the system prompt |

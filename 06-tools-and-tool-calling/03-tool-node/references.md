# References — ToolNode

## Official Documentation (`>=1.0.0`)

- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Nodes, edges, `Command`, and state reducers.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `ToolNode`, `InjectedState`, `InjectedStore`, and `ToolRuntime`.
- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools) — Tool definitions, `InjectedToolCallId`, and artifacts.
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents) — Middleware and `wrap_tool_call` patterns in `create_agent`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Runtime execution semantics.
- [LangChain Academy](https://academy.langchain.com/) — Hands-on LangGraph prebuilt node lessons.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of `ToolNode`.

## Current (`>=1.0.0`) vs Deprecated APIs

| Feature | Current Recommended API (`>=1.0.0`) | Legacy / Deprecated API |
| :--- | :--- | :--- |
| Prebuilt tool executor node | `from langgraph.prebuilt import ToolNode` | Legacy `ToolExecutor` (removed) |
| Interception / guardrails | `ToolNode(..., wrap_tool_call=..., awrap_tool_call=...)` | Subclassing `ToolNode` internals |
| State updates from tools | Return `langgraph.types.Command(update=...)` + `InjectedToolCallId` | Mutating passed `state` dict in place |
| High-level prebuilt agent | `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` (deprecated) |

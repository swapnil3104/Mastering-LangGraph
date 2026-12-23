# References — External API Integration

## Official Documentation (`>=1.0.0`)

- [LangChain MCP Documentation](https://docs.langchain.com/oss/python/langchain/mcp) — Connecting MCP servers via `langchain-mcp-adapters` and `MultiServerMCPClient`.
- [LangChain MCP Adapters Repository](https://github.com/langchain-ai/langchain-mcp-adapters) — Official LangChain adapter library for MCP tools.
- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools) — `content_and_artifact`, runtime injection, and schema best practices.
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents) — Integrating external API and MCP tools with `create_agent`.
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Using external API tools inside custom `StateGraph` workflows.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Architecture and production deployment overview.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Prebuilt nodes and runtime references.
- [LangChain Academy](https://academy.langchain.com/) — End-to-end integration tutorials.

## Current (`>=1.0.0`) vs Deprecated APIs

| Integration Need | Current Recommended API (`>=1.0.0`) | Legacy / Deprecated API |
| :--- | :--- | :--- |
| MCP server tool loading | `langchain-mcp-adapters` (`MultiServerMCPClient`) | Custom ad-hoc RPC glue |
| Large API payloads | `@tool(response_format="content_and_artifact")` | Dumping raw `response.json()` into LLM context |
| Auth & secrets | Server-side client config / `ToolRuntime.context` / `InjectedToolArg` | Accepting `api_key` or arbitrary `url` from LLM |
| High-level prebuilt agent | `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` (deprecated) |

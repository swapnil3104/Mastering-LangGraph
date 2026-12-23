# References — Understanding Tools

## Official Documentation (`>=1.0.0`)

- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools) — Defining tools, `@tool`, schemas, `ToolMessage`, and artifacts.
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents) — How `create_agent` uses tool calling under the hood.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Core execution model and message passing.
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Building message-driven workflows with `StateGraph`.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete class and function reference.
- [LangChain Academy](https://academy.langchain.com/) — Free structured video courses covering tool calling and LangGraph fundamentals.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, release notes, and examples.

## Current (`>=1.0.0`) vs Deprecated APIs

| Use Case | Current Recommended API (`>=1.0.0`) | Legacy / Deprecated API |
| :--- | :--- | :--- |
| Defining tools | `from langchain_core.tools import tool, StructuredTool` | `Tool.from_function` (legacy single-string input style) |
| High-level prebuilt agent | `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` (deprecated) |
| Custom graph tool loop | `from langgraph.prebuilt import ToolNode, tools_condition` | Custom string-parsing ReAct loops |
| Hidden runtime arguments | `InjectedToolArg`, `InjectedState`, `ToolRuntime` | Passing secrets/user IDs as LLM-visible parameters |
| External protocol tools | `langchain-mcp-adapters` ([MCP Docs](https://docs.langchain.com/oss/python/langchain/mcp)) | Hand-rolled ad-hoc RPC wrappers |

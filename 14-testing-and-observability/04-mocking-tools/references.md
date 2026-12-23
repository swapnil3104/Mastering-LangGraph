# References — Mocking Tools

## Official Documentation

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test) — Isolating external services and tools in deterministic offline tests.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Understanding how `ToolNode` dispatches tool calls and routes results back into state.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `ToolNode` parameters including `handle_tool_errors`.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Upstream `ToolNode` implementation and error-handling test suite.
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Inspecting tool call arguments, error messages, and retries in traces.
- [LangChain Academy](https://academy.langchain.com/) — Practical modules on tools, error handling, and reliable agent design.

## Python Mocking References

- `unittest.mock.MagicMock`, `AsyncMock`, `patch` — Standard library spies, stubs, and call assertions.
- `pytest` `monkeypatch` — Safe scoped patching of environment variables and module attributes.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Current (`langgraph>=1.0.0` / `langchain>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `ToolNode(tools, handle_tool_errors=True)` | Legacy `ToolExecutor` | `ToolNode` is the canonical v1+ prebuilt node for tool execution and error handling. |
| `from langchain_core.tools import tool` | Legacy custom `BaseTool` boilerplate for simple functions | `@tool` produces schema-validated tools compatible with DI factories. |
| `from langchain.agents import create_agent` (or `StateGraph` + `ToolNode`) | `langgraph.prebuilt.create_react_agent` | Use current agent constructors when testing high-level agent wrappers. |
| `LANGSMITH_TRACING` / `LANGSMITH_API_KEY` | `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY` | Use `LANGSMITH_*` environment variables everywhere. |

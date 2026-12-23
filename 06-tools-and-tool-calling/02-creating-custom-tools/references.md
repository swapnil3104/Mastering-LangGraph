# References — Creating Custom Tools

## Official Documentation (`>=1.0.0`)

- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools) — `@tool`, `StructuredTool`, `args_schema`, `ToolRuntime`, and `content_and_artifact`.
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents) — Passing custom tools and runtime context to `create_agent`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Graph execution model and state injection.
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Custom state schemas and runtime configuration.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `InjectedState`, `InjectedStore`, and `ToolRuntime` references.
- [LangChain Academy](https://academy.langchain.com/) — Guided modules on tool creation and agent state.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source and migration notes.

## Current (`>=1.0.0`) vs Deprecated APIs

| Feature | Current Recommended API (`>=1.0.0`) | Legacy / Deprecated API |
| :--- | :--- | :--- |
| Standard tool decorator | `from langchain_core.tools import tool` | `Tool` with single untyped string input |
| Programmatic tool creation | `StructuredTool.from_function()` | Manual subclassing for simple stateless callables |
| Runtime context & state in tools | `ToolRuntime` (`langgraph.prebuilt` or `langchain.tools`) / `InjectedState` | Global mutable variables or LLM-supplied `user_id` args |
| Caller-injected secrets | `Annotated[str, InjectedToolArg]` | Hardcoding secrets or exposing `api_key` in schema |
| High-level agent builder | `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` (deprecated) |

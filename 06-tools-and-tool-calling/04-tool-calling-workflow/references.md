# References — Tool-Calling Workflow

## Official Documentation (`>=1.0.0`)

- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `StateGraph`, cycles, conditional edges, and `recursion_limit`.
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents) — `create_agent` (replaces deprecated `create_react_agent`).
- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools) — Tool contracts and execution semantics.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Checkpointing, streaming, and supersteps.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `MessagesState`, `ToolNode`, `tools_condition`, and `GraphRecursionError`.
- [LangChain Academy](https://academy.langchain.com/) — Full walkthroughs of LangGraph cyclic workflows.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Examples and release guides.

## Current (`>=1.0.0`) vs Deprecated APIs

| Workflow Need | Current Recommended API (`>=1.0.0`) | Legacy / Deprecated API |
| :--- | :--- | :--- |
| Prebuilt agent loop | `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` (deprecated) |
| Custom tool loop | `StateGraph` + `ToolNode` + `tools_condition` | Legacy `AgentExecutor` |
| Message reducer | `MessagesState` / `Annotated[list[AnyMessage], add_messages]` | Manual list concatenation inside every node |

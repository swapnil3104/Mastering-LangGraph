# References — Multiple Tools

## Official Documentation (`>=1.0.0`)

- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools) — Tool naming, schemas, and multi-tool patterns.
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Parallel execution inside `ToolNode` and graph state aggregation.
- [LangChain Agents Guide](https://docs.langchain.com/oss/python/langchain/agents) — Managing tool lists inside `create_agent`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Concurrency and superstep guarantees.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `ToolNode` and `tools_condition`.
- [LangChain Academy](https://academy.langchain.com/) — Multi-tool agent exercises.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Parallel execution implementation details.

## Current (`>=1.0.0`) vs Deprecated APIs

| Need | Current Recommended API (`>=1.0.0`) | Legacy / Deprecated API |
| :--- | :--- | :--- |
| Parallel tool execution | `ToolNode(tools)` (auto-parallel) | Manual thread loops |
| High-level multi-tool agent | `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` (deprecated) |
| Large tool catalogs | Dynamic per-request tool binding / retrieval | Binding 50+ tools statically on every turn |

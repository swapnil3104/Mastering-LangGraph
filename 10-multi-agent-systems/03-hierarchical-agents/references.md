# References — Hierarchical Agents

## Official Documentation

- [LangGraph Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) — Direct vs. wrapper-node subgraphs, state transformation, checkpointer modes, and `subgraphs=True` streaming.
- [LangGraph Graph API (`Command.PARENT`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Navigating from a nested subgraph back to a parent node with `Command(graph=Command.PARENT)`.
- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent) — Scaling multi-agent systems with hierarchical teams and subagents.
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Designing composable agent teams.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Namespaced execution and durable state.

## API References & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>= 1.0.0`) vs. Deprecated APIs

| Use This (Current `>= 1.0.0`) | Instead Of (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | Current leaf-agent and team-lead factory. |
| `Command(update=..., goto=..., graph=Command.PARENT)` | Global flags / exceptions to escape a subgraph | Built-in parent-graph navigation primitive for direct subgraph nodes. |
| Explicit wrapper node mapping `ParentState ↔ TeamState` | Sharing one giant mutable `TypedDict` across all hierarchy levels | Prevents context rot and schema collisions. |

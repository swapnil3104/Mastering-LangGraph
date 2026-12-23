# References — ReAct Agent

## Foundational Paper

- [ReAct: Synergizing Reasoning and Acting in Language Models (Yao et al., 2022)](https://arxiv.org/abs/2210.03629) — Original paper showing that interleaving reasoning traces with actions improves factuality and task completion.

## Official Documentation

- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents) — Recommended high-level ReAct harness with composable `middleware`.
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Official LangGraph guide to building tool-calling agent loops.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Custom `StateGraph`, `MessagesState`, conditional edges, and `recursion_limit`.
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1) — Official deprecation notice for `langgraph.prebuilt.create_react_agent`.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — API signatures for `ToolNode` and `tools_condition`.
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) — Practical guidance on agent loops and stopping conditions.
- [LangChain Academy](https://academy.langchain.com/) — Guided tutorials on building ReAct agents in LangGraph.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and examples.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Deprecated) | Notes |
| :--- | :--- | :--- |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | Deprecated in v1, slated for removal in v2.0. |
| `StateGraph` + `ToolNode` + `tools_condition` | Custom regex `Thought/Action` text parsers | Native structured tool calling is safer and faster. |

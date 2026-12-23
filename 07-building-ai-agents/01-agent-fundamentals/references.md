# References — Agent Fundamentals

## Official Documentation

- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Authoritative guide contrasting workflows (chaining, routing, parallelization) with autonomous agents.
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents) — Current prebuilt agent API and `middleware` architecture running on LangGraph.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `StateGraph`, reducers, conditional edges, `Command`, and `recursion_limit`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level architecture of LangGraph's stateful execution runtime.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Module and signature reference.
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1) — Migration guide and deprecation notices.

## Foundational Reading & Courses

- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) — Essential engineering guidance on when to prefer simple workflows over agents.
- [ReAct Paper (Yao et al., 2022)](https://arxiv.org/abs/2210.03629) — Introduces interleaving reasoning traces with tool actions.
- [LangChain Academy](https://academy.langchain.com/) — Hands-on LangGraph and LangChain courses.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, examples, and release tags.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Deprecated) | Notes |
| :--- | :--- | :--- |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | `create_react_agent` is deprecated in LangGraph v1 and scheduled for removal in v2.0. |
| `StateGraph`, `MessagesState`, `ToolNode`, `tools_condition`, `Command` | — | Core LangGraph primitives; **not** deprecated. |

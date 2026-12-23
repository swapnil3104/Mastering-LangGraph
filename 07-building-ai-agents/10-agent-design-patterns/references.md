# References — Agent Design Patterns

## Core Guides & Papers

- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) — Canonical taxonomy of chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer, and agents.
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Idiomatic LangGraph implementations for every pattern.
- [ReAct Paper (Yao et al., 2022)](https://arxiv.org/abs/2210.03629) — Foundational reasoning-and-acting loop.

## Official Documentation

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `Send`, `Command`, reducers, and subgraph composition.
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents) — Embedding high-level agents with middleware inside larger pattern graphs.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Runtime architecture and design principles.
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1) — Current vs. deprecated APIs.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Module reference.
- [LangChain Academy](https://academy.langchain.com/) — Full project-based courses.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Official examples and updates.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Deprecated) | Notes |
| :--- | :--- | :--- |
| `StateGraph` + `Send` + `Command` (+ `langchain.agents.create_agent` when a worker needs tools) | `langgraph.prebuilt.create_react_agent` | Deprecated in LangGraph v1; removal slated for v2.0. |

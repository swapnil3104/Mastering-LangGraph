# References — Agent Supervision

## Official Documentation

- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Multi-step routing, supervision, and orchestration guidance.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `Command` routing and graph composition.
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents) — `HumanInTheLoopMiddleware` and policy middleware.
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1) — Current LangGraph 1.x APIs.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `Command`, `interrupt`, and runtime references.
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) — Oversight, guardrails, and routing patterns.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Deprecated) | Notes |
| :--- | :--- | :--- |
| `StateGraph` + `Command` (+ `HumanInTheLoopMiddleware` in `create_agent`) | `langgraph.prebuilt.create_react_agent` | Keep deterministic policy thresholds in code. |

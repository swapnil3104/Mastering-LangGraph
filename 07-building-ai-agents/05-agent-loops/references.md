# References — Agent Loops

## Official Documentation

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Supersteps, cycles, and `recursion_limit`.
- [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents) — `ModelCallLimitMiddleware` and `ToolCallLimitMiddleware`.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `GraphRecursionError`, `RemainingSteps`, and graph runtime config.
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1) — Current LangGraph 1.x APIs.
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) — Stopping conditions and guardrails for autonomous loops.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Deprecated) | Notes |
| :--- | :--- | :--- |
| `ModelCallLimitMiddleware` / `ToolCallLimitMiddleware` in `create_agent` | Unbounded `create_react_agent` loops | Deprecated `langgraph.prebuilt.create_react_agent` should not be used in new code. |
| State-based `loop_guard` + `recursion_limit` | Catching `GraphRecursionError` as normal business flow | Always handle expected limits gracefully in graph routing. |

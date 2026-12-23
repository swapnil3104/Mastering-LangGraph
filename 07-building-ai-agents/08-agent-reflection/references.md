# References — Agent Reflection

## Official Documentation & Research

- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Official Evaluator-Optimizer and reflection workflow examples.
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) — Evaluator-Optimizer design guidance and trade-offs.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Cyclic `StateGraph` and `Command` routing.
- [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1) — Current LangGraph 1.x API guidance.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Graph runtime reference.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Reflection and self-critique examples.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Deprecated) | Notes |
| :--- | :--- | :--- |
| Explicit `StateGraph` Generator ↔ Critic loop + `Command` | Deprecated `langgraph.prebuilt.create_react_agent` | Custom topology gives clean rubric/best-draft state control. |

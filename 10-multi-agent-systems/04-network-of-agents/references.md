# References — Network of Agents

## Official Documentation

- [LangChain Multi-Agent Overview (Handoffs & Swarms)](https://docs.langchain.com/oss/python/langchain/multi-agent) — Direct peer-to-peer handoff architecture and sticky active-agent patterns.
- [LangGraph Graph API (`Command`)](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Using `Command(update=..., goto=...)` for direct node-to-node routing.
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Choosing between deterministic edges, supervisors, and autonomous networks.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Checkpointing and recursion limits.

## API References & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>= 1.0.0`) vs. Deprecated APIs

| Use This (Current `>= 1.0.0`) | Instead Of (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | Current peer-agent factory built on LangGraph runtime. |
| `StateGraph` + `Command(update=..., goto=...)` | Ad-hoc mutable router dicts without type hints | Explicit neighbor annotations enable validation and graph rendering. |
| Shared `guard_transfer()` helper + `fallback` node | Relying solely on `recursion_limit` | Stops ping-pong loops early and gracefully. |

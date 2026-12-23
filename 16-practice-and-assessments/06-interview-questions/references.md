# References — Interview Questions

## Official LangGraph & LangChain Documentation

- [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level orchestration model and key differentiators.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Deterministic vs autonomous design spectrum.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Reducers, `Command`, `Send`, and schema isolation.
- [Multi-Agent Systems](https://docs.langchain.com/oss/python/langchain/multi-agent) — Supervisor, hierarchical, and handoff/swarm architectures.
- [Persistence & Memory](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointers vs `Store`, thread isolation, and time travel.
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts) — Re-execution semantics and idempotent gate design.
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Fault tolerance, retries, and crash recovery.
- [Testing LangGraph Apps](https://docs.langchain.com/oss/python/langgraph/test) — Unit, integration, and CI evaluation strategies.

## Foundational Engineering Guides & Papers

- [Building Effective Agents (Anthropic)](https://www.anthropic.com/research/building-effective-agents) — Industry-standard taxonomy of workflows and agents.
- [Pregel Paper (Google Research, 2010)](https://research.google/pubs/pregel-a-system-for-large-scale-graph-processing/) — Bulk Synchronous Parallel (BSP) model behind LangGraph's super-step runtime.
- [LangChain Academy](https://academy.langchain.com/) — Official free courses reinforcing production architecture trade-offs.

## Current (`>= 1.0.0`) vs Deprecated APIs

| Legacy / Deprecated | Current (`>= 1.0.0`) |
| :--- | :--- |
| `langgraph.prebuilt.create_react_agent` | `langchain.agents.create_agent` |
| `StateGraph(..., config_schema=...)` | `StateGraph(..., context_schema=...)` |
| `StateGraph(..., input=..., output=...)` | `StateGraph(..., input_schema=..., output_schema=...)` |
| `MessageGraph` | `StateGraph(MessagesState)` |
| `MemorySaver` (alias) | `InMemorySaver` (`langgraph.checkpoint.memory`) |

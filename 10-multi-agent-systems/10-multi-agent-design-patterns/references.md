# References — Multi-Agent Design Patterns

## Official Documentation

- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent) — Complete overview of subagents, handoffs, routers, and hybrid patterns.
- [LangGraph Workflows & Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Core workflow & agent building blocks (chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer).
- [LangGraph Graph API (`Command`, `Send`, Reducers)](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Composing patterns with LangGraph primitives.
- [LangGraph Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) — Encapsulating composed patterns as reusable modules.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Durable execution, persistence, and HITL foundations.

## API References & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>= 1.0.0`) vs. Deprecated APIs

| Use This (Current `>= 1.0.0`) | Instead Of (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | Unified v1 agent factory used across all specialist nodes. |
| `Command` + `Send` + `interrupt()` | Ad-hoc global callbacks or uncheckpointed pauses | Native atomic routing, dynamic parallelism, and durable HITL. |
| Composed deterministic workflows + targeted agents | Unconstrained autonomous swarms for every task | Better predictability, lower cost, easier evals. |

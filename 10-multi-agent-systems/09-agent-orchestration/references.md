# References — Agent Orchestration

## Official Documentation

- [LangGraph Workflows & Agents (Orchestrator-Workers)](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Official orchestrator-workers and dynamic planning patterns.
- [LangGraph Graph API (`Send`, `Command`, Reducers)](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Scheduling parallel waves and merging step updates safely.
- [LangGraph Overview (Durable Execution)](https://docs.langchain.com/oss/python/langgraph/overview) — Checkpointing and resilient multi-wave execution.
- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent) — Coordinating planning and specialist execution.

## API References & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>= 1.0.0`) vs. Deprecated APIs

| Use This (Current `>= 1.0.0`) | Instead Of (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| Deterministic Python DAG scheduler + `Send()` | Hoping one prompt executes multi-step dependencies in order | Predictable, testable, parallelizable waves. |
| Keyed upsert reducer (`merge_steps_by_id`) | Append-only `operator.add` on mutable plan steps | Prevents duplicate stale step entries. |
| `from langchain.agents import create_agent` | `from langgraph.prebuilt import create_react_agent` | Unified v1 step executor agent factory. |

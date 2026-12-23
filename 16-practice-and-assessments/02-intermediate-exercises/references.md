# References — Intermediate Exercises

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Parallel edges, custom reducers, `Command`, and `Send`.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — Super-steps, channels, and merge rules.
- [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointers, threads, and state history.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Official orchestrator-worker and parallelization patterns.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `Command`, `Send`, `InMemorySaver`.

## Current (`>= 1.0.0`) vs Deprecated APIs

- **Current:** `from langgraph.checkpoint.memory import InMemorySaver` (standard Python name).
- **Current:** `Command` and `Send` from `langgraph.types`.
- **Current:** `StateGraph(..., context_schema=...)` (replaces deprecated `config_schema`).

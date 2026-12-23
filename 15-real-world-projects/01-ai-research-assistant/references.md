# References — AI Research Assistant

## Official LangGraph & LangChain Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Core execution model, supersteps, and durable workflows.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Orchestrator–worker (`Send`) and evaluator–optimizer patterns.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `StateGraph`, reducers, conditional edges, `Send`, and `RetryPolicy`.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointers (`InMemorySaver`, Postgres), threads, and `get_state_history`.
- [Agentic RAG](https://docs.langchain.com/oss/python/langgraph/agentic-rag) — Evidence grading and self-corrective synthesis concepts.

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>=1.0.0`) vs. Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Deprecated / Replaced |
| :--- | :--- | :--- |
| Prebuilt ReAct agent | `langchain.agents.create_agent` | `langgraph.prebuilt.create_react_agent` (deprecated in v1) |
| Runtime context typing | `StateGraph(State, context_schema=MyContext)` + `runtime.context` | `config_schema=` parameter (deprecated in favor of `context_schema=`) |
| Checkpointer import | `from langgraph.checkpoint.memory import InMemorySaver` | Older references to `MemorySaver` alias (prefer `InMemorySaver` for clarity) |
| Node retry policy | `add_node(..., retry_policy=RetryPolicy(...))` | Older `retry=` keyword argument in pre-1.0 releases |

# References — Autonomous Task Execution Agent

## Official LangGraph & LangChain Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Durable execution and superstep architecture.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Autonomous loops vs. structured workflows.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `Command`, `context_schema`, `Runtime`, and reducers.
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts) — Risk-gated human approvals for irreversible actions.
- [Persistence & Long-Term Memory](https://docs.langchain.com/oss/python/langgraph/persistence) — `InMemorySaver` checkpointing and `InMemoryStore` run archives.

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>=1.0.0`) vs. Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Deprecated / Replaced |
| :--- | :--- | :--- |
| Prebuilt agent | `langchain.agents.create_agent` | `langgraph.prebuilt.create_react_agent` (deprecated in v1) |
| Runtime safety policy | `StateGraph(State, context_schema=ExecutionPolicy)` + `Runtime` | `config_schema=` (deprecated) |
| Checkpointer / Store | `InMemorySaver` + `InMemoryStore` | Legacy `MemorySaver` alias |

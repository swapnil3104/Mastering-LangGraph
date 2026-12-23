# References — Personal AI Assistant

## Official LangGraph & LangChain Documentation

- [Persistence & Long-Term Memory](https://docs.langchain.com/oss/python/langgraph/persistence) — `InMemorySaver` vs `InMemoryStore` and Postgres backends.
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts) — Dynamic confirmation flows before destructive tool calls.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `context_schema`, `Runtime`, and `Command`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>=1.0.0`) vs. Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Deprecated / Replaced |
| :--- | :--- | :--- |
| Prebuilt agent | `langchain.agents.create_agent` | `langgraph.prebuilt.create_react_agent` (deprecated in v1) |
| Runtime user scoping | `StateGraph(State, context_schema=AssistantContext)` + `Runtime` | `config_schema=` (deprecated) |
| Checkpointer / Store | `InMemorySaver` + `InMemoryStore` | Storing long-term preferences inside single-thread state |

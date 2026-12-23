# References — Document Processing Agent

## Official LangGraph & LangChain Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `Send`, `Command`, `context_schema`, and reducers.
- [Interrupts (HITL)](https://docs.langchain.com/oss/python/langgraph/interrupts) — Exception review queues and resumption.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>=1.0.0`) vs. Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Deprecated / Replaced |
| :--- | :--- | :--- |
| Prebuilt agent | `langchain.agents.create_agent` | `langgraph.prebuilt.create_react_agent` (deprecated in v1) |
| Runtime thresholds | `StateGraph(State, context_schema=IdpContext)` + `Runtime` | `config_schema=` (deprecated) |
| Dynamic exception pause | `interrupt(payload)` + `Command(resume=...)` | Legacy static breakpoints |

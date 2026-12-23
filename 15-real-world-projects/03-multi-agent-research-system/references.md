# References — Multi-Agent Research System

## Official LangGraph & LangChain Documentation

- [Multi-Agent Systems](https://docs.langchain.com/oss/python/langchain/multi-agent) — Supervisor, handoffs, and multi-agent coordination patterns.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Subgraphs, `Command`, `Send`, and reducers.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Orchestrator–worker and evaluator–optimizer architectures.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointer propagation across parent graphs and subgraphs.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>=1.0.0`) vs. Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Deprecated / Replaced |
| :--- | :--- | :--- |
| Prebuilt agent node | `langchain.agents.create_agent` | `langgraph.prebuilt.create_react_agent` (deprecated in v1) |
| Runtime context schema | `StateGraph(State, context_schema=...)` + `Runtime` | `config_schema=` (deprecated) |
| Dynamic agent handoffs | `Command(goto=..., update=...)` | Ad-hoc string flags paired with bloated conditional edge tables |

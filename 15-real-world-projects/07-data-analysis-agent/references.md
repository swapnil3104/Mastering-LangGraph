# References — Data Analysis Agent

## Official LangGraph & LangChain Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `Command`, `context_schema`, `Runtime`, and `RetryPolicy`.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Self-correction loops and deterministic validation.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

## API Reference & Learning Resources

- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>=1.0.0`) vs. Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Deprecated / Replaced |
| :--- | :--- | :--- |
| Prebuilt agent | `langchain.agents.create_agent` | `langgraph.prebuilt.create_react_agent` (deprecated in v1) |
| Runtime ACL / row caps | `StateGraph(State, context_schema=AnalysisContext)` + `Runtime` | `config_schema=` (deprecated) |
| Node retry policy | `add_node(..., retry_policy=RetryPolicy(...))` | Older `retry=` kwarg |

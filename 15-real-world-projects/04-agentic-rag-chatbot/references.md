# References — Agentic RAG Chatbot

## Official LangGraph & LangChain Documentation

- [Agentic RAG](https://docs.langchain.com/oss/python/langgraph/agentic-rag) — Official CRAG / Self-RAG LangGraph guide.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Routing and evaluator–optimizer loops.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `StateGraph`, `Command`, conditional edges, and reducers.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Multi-turn thread checkpointing and state resets.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>=1.0.0`) vs. Deprecated APIs

| Area | Current (`langgraph>=1.0.0`) | Deprecated / Replaced |
| :--- | :--- | :--- |
| Prebuilt agent helper | `langchain.agents.create_agent` | `langgraph.prebuilt.create_react_agent` (deprecated in v1) |
| Runtime ACL / tenant context | `StateGraph(State, context_schema=...)` + `Runtime` | `config_schema=` (deprecated) |
| Checkpointer | `InMemorySaver` (dev) / `PostgresSaver` (prod) | Legacy `MemorySaver` alias |

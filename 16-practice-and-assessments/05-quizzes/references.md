# References — Quizzes

## Official Documentation Mapped by Quiz Domain

- **Core Architecture & State:** [LangGraph Python Overview](https://docs.langchain.com/oss/python/langgraph/overview) and [Graph API Guide](https://docs.langchain.com/oss/python/langgraph/graph-api) — Super-steps, channels, reducers, `add_messages`, and `RemoveMessage`.
- **Control Flow & Agents:** [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) and [LangChain Agents (`create_agent`)](https://docs.langchain.com/oss/python/langchain/agents) — `Command`, `Send`, subgraphs, and `Command.PARENT`.
- **Persistence & Memory:** [Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointers (`InMemorySaver`, `PostgresSaver`) vs cross-thread `Store`.
- **Human-in-the-Loop:** [Interrupts Guide](https://docs.langchain.com/oss/python/langgraph/interrupts) — `interrupt()`, `Command(resume=...)`, and node re-execution rules.
- **Streaming & Observability:** [Streaming Guide](https://docs.langchain.com/oss/python/langgraph/streaming) — `values`, `updates`, `messages`, `custom`, and `debug` stream modes.
- **v1.0 Migration:** [LangGraph v1 Release Notes](https://docs.langchain.com/oss/python/releases/langgraph-v1) — Breaking changes and updated imports.

## Current (`>= 1.0.0`) vs Deprecated APIs

| Legacy / Deprecated | Current (`>= 1.0.0`) |
| :--- | :--- |
| `langgraph.prebuilt.create_react_agent` | `langchain.agents.create_agent` |
| `StateGraph(..., config_schema=...)` | `StateGraph(..., context_schema=...)` |
| `MessageGraph` | `StateGraph(MessagesState)` |
| `LANGCHAIN_TRACING_V2` | `LANGSMITH_TRACING` |

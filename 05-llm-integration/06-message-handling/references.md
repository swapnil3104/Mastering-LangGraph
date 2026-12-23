# References — Message Handling

## Official Documentation

- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages) — Message classes, content blocks, `trim_messages()`, and roles.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `MessagesState`, `add_messages`, `RemoveMessage`, and `REMOVE_ALL_MESSAGES`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Stateful conversation persistence.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Reducer and message graph helpers.
- [LangChain Academy](https://academy.langchain.com/) — Short-term memory & summarization modules.

## Current (`>=1.0.0`) vs Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Reason |
| :--- | :--- | :--- |
| `MessagesState` / `add_messages` | `MessageGraph` | Unified `StateGraph` API in LangGraph `>=1.0.0`. |
| `StateGraph` + checkpointer + `trim_messages` / summary | `ConversationBufferMemory` / `ConversationSummaryMemory` | Legacy LangChain memory classes are deprecated in favor of LangGraph state. |
| `RemoveMessage(id=REMOVE_ALL_MESSAGES)` | Returning `{"messages": []}` expecting a reset | `add_messages` treats empty list as no-op. |
| `langchain_core.messages.trim_messages` | Naive `messages[-k:]` slicing | Avoids dropping system prompts or splitting tool-call pairs. |

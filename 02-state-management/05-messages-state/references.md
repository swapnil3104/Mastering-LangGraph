# References — MessagesState

## Official Documentation

- [MessagesState & `add_messages`](https://docs.langchain.com/oss/python/langgraph/graph-api#messagesstate) — Core API documentation for message state and ID-based reduction.
- [LangGraph Add Memory](https://docs.langchain.com/oss/python/langgraph/add-memory) — Short-term thread memory, message trimming, summarization, and `RemoveMessage`.
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointing multi-turn conversations with `InMemorySaver` and production savers.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `MessagesState`, `add_messages`, `REMOVE_ALL_MESSAGES`.

## Learning Resources

- [LangChain Academy](https://academy.langchain.com/) — Building conversational memory and summarization graphs.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of `add_messages` in `langgraph/graph/message.py`.

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current API (`langgraph>=1.0.0`) | Deprecated / Avoid | Notes |
| :--- | :--- | :--- | :--- |
| Message graph | `StateGraph(MessagesState)` (or subclass) | `MessageGraph` | `MessageGraph` is deprecated; `StateGraph` supports extra fields. |
| Message reducer | `add_messages` (`langgraph.graph.message`) | `operator.add` for chat | Supports coercion, ID upserts, and `RemoveMessage`. |
| In-memory saver | `InMemorySaver` | Older `MemorySaver` mentions | Standard name in LangGraph v1.0+. |
| Clearing messages | `RemoveMessage(id=REMOVE_ALL_MESSAGES)` | Overwriting with `[]` | Works cleanly inside `add_messages`. |

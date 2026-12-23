# References — Conversation History

## Official Documentation

- [LangGraph Add Memory Guide](https://docs.langchain.com/oss/python/langgraph/add-memory) — Trimming, deleting (`RemoveMessage`), and summarizing conversation history.
- [LangGraph Persistence Guide](https://docs.langchain.com/oss/python/langgraph/persistence) — Checkpointer storage implications of long message lists.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — `MessagesState`, `add_messages`, and `REMOVE_ALL_MESSAGES`.
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/) — `trim_messages`, `RemoveMessage`, and reducer APIs.

## Further Learning

- [LangChain Academy](https://academy.langchain.com/) — Memory trimming and summarization modules.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Message reducer source code (`langgraph/graph/message.py`).

## Current (`>=1.0.0`) vs. Deprecated / Legacy APIs

| Current (`langgraph>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `RemoveMessage(id=REMOVE_ALL_MESSAGES)` | Overwriting `messages` with `[]` under `add_messages` | Returning `[]` is a no-op under `add_messages`; use the sentinel. |
| `trim_messages(..., strategy="last", include_system=True, start_on="human")` | Naive `messages[-N:]` slicing | Avoids dropping system prompts or splitting tool-call pairs. |
| `add_messages` + `RemoveMessage` | Manual custom list-diff reducers | Standard, tested, ID-safe deletion semantics. |

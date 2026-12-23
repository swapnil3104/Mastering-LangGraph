# References — LLM Fundamentals

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models) — Core chat model concepts, parameters (`temperature`, `max_tokens`, `timeout`), and usage tracking.
- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages) — `AIMessage`, `usage_metadata`, `response_metadata`, and role types.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Stateful orchestration over stateless LLM invocations.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Building `StateGraph` nodes, reducers, and conditional edges.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Authoritative class and method documentation.
- [LangChain Academy](https://academy.langchain.com/) — Guided hands-on LangGraph courses.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, issues, and migration notes.

## Current (`>=1.0.0`) vs Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Reason |
| :--- | :--- | :--- |
| `init_chat_model()` / `BaseChatModel` | `OpenAI()` text completion wrapper / `BaseLLM` | Modern models are chat/message-native with tool calling and `usage_metadata`. |
| `AIMessage.usage_metadata` | Parsing `response_metadata["token_usage"]` directly | Normalized keys (`input_tokens`, `output_tokens`, `total_tokens`) work across providers. |
| `StateGraph(State)` with typed reducers | `MessageGraph` | Removed/replaced in favor of explicit `StateGraph` + `MessagesState`. |
| `from langchain_core.messages import ...` | `from langchain.schema import ...` | Legacy namespace deprecated since LangChain 0.1/0.2. |

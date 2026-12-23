# References — Chat Model Integration

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models) — `init_chat_model()`, provider syntax, invocation methods (`invoke`, `stream`, `batch`), and parameters.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Nodes, `RunnableConfig`, `MessagesState`, and streaming modes.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Core orchestration architecture.
- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages) — `AIMessage`, `AIMessageChunk`, and message merging.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `StateGraph` and `CompiledStateGraph.stream` specs.
- [LangChain Academy](https://academy.langchain.com/) — Hands-on streaming and graph integration modules.

## Current (`>=1.0.0`) vs Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Reason |
| :--- | :--- | :--- |
| `from langchain.chat_models import init_chat_model` | Hardcoded `OpenAI()` / `ChatAnthropic` everywhere | Unified provider-agnostic initialization. |
| `graph.stream(..., stream_mode="messages")` | Manual `astream_events(version="v1")` for basic token streaming | Simpler, first-class LangGraph token streaming API. |
| `model.invoke()` / `model.ainvoke()` | `model.predict()` / `model.predict_messages()` / `model()` | Deprecated callable/predict helpers replaced by Runnable API. |
| `StateGraph(MessagesState)` | `MessageGraph` | Unified graph state builder in LangGraph `>=1.0.0`. |

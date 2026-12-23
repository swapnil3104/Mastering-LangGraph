# References — Streaming

## Official Documentation

- [Streaming Guide](https://docs.langchain.com/oss/python/langgraph/streaming) — Complete coverage of `values`, `updates`, `messages`, `custom`, `debug`, `subgraphs=True`, and `version="v2"`.
- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Node definitions, subgraphs, and runtime execution context.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — Understanding what is persisted in checkpoints vs. streamed ephemerally.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Signatures for `stream`, `astream`, and `get_stream_writer`.
- [LangChain Academy](https://academy.langchain.com/) — Hands-on streaming labs.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Runtime streaming internals.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| Custom stream emission | `from langgraph.config import get_stream_writer` (or `runtime.stream_writer`) | Passing custom callbacks manually through `RunnableConfig` |
| Stream modes | `stream_mode=["updates", "custom", "messages"]` | Ad-hoc parsing of `astream_events(version="v1")` |
| Unified envelope format | `version="v2"` (`{"type", "ns", "data"}`) or default `(mode, chunk)` tuples | Undocumented internal event dict keys |
| Runtime context with writer | `StateGraph(State, context_schema=Ctx)` + `runtime: Runtime[Ctx]` | `config_schema=Ctx` (deprecated) |

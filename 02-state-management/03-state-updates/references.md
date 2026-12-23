# References — State Updates

## Official Documentation

- [LangGraph Graph API — State](https://docs.langchain.com/oss/python/langgraph/graph-api#state) — Partial updates and default overwrite channel rules.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Practical patterns for updating state inside nodes and manual edits with `update_state`.
- [LangGraph Streaming](https://docs.langchain.com/oss/python/langgraph/streaming) — Observing `stream_mode="updates"` vs `stream_mode="values"`.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `InvalidUpdateError`, `CompiledStateGraph.stream`, and `update_state`.

## Learning Resources

- [LangChain Academy](https://academy.langchain.com/) — State update mechanics and debugging tips.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Channel write validation and `LastValue` source code.

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current API (`langgraph>=1.0.0`) | Deprecated / Avoid | Notes |
| :--- | :--- | :--- | :--- |
| Updating state from nodes | Return partial `dict` (or `Command(update=..., goto=...)`) | Returning full `{**state, ...}` | Partial dicts avoid parallel `InvalidUpdateError`. |
| Streaming deltas | `app.stream(..., stream_mode="updates")` | Parsing full snapshots manually | Emits exact per-node deltas directly. |
| Schema arguments | `input_schema` / `output_schema` / `context_schema` | `input` / `output` / `config_schema` | Current v1.0+ keyword names. |

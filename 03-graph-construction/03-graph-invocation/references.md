# References — Graph Invocation

Curated official documentation and reference material for executing and streaming compiled LangGraph graphs.

## 📚 Official Documentation

- [LangGraph Streaming Guide](https://docs.langchain.com/oss/python/langgraph/streaming) — Complete coverage of `stream_mode` (`values`, `updates`, `messages`, `custom`, `debug`), multi-mode streaming, and `subgraphs=True`.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Invoking graphs, passing `config` and `context`, and setting `recursion_limit`.
- [Graph API Overview](https://docs.langchain.com/oss/python/langgraph/graph-api) — Runtime concepts (`CompiledStateGraph`, Pregel execution loop, `RunnableConfig`).
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Production execution model, async readiness, and observability.

## 🔎 API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Signatures for `invoke`, `ainvoke`, `batch`, `abatch`, `stream`, `astream`, and `get_stream_writer`.
- [LangChain Academy](https://academy.langchain.com/) — Deep dives on streaming architectures and async deployment.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Pregel runner source code and streaming examples.

## ⚠️ Current (`langgraph>=1.0.0`) vs. Deprecated APIs

| Area | Current (`>=1.0.0`) | Deprecated / Legacy | Notes |
| :--- | :--- | :--- | :--- |
| Custom stream events | `from langgraph.config import get_stream_writer` + `stream_mode="custom"` | Passing ad-hoc callbacks for progress logs | `get_stream_writer()` works seamlessly inside both sync and async nodes (Python 3.11+ recommended for async context propagation). |
| Per-run immutable deps | `app.invoke(state, context=...)` with `context_schema` | Putting DB clients / secrets inside `config["configurable"]` | Keep `config["configurable"]` for serializable execution metadata like `thread_id`; use `context=` for runtime dependencies. |
| Default stream mode | Explicitly pass `stream_mode="updates"` or `"values"` | Relying on implicit defaults | Explicit `stream_mode` prevents accidental breaking assumptions across LangGraph versions. |
| Token + state streaming | `stream(input, stream_mode=["updates", "messages"])` | Using verbose `astream_events(version="v1")` for simple UIs | `stream_mode=["updates", "messages"]` provides structured, lightweight `(mode, chunk)` tuples. |

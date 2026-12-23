# References — StateGraph

Curated official documentation, API references, and migration guidance for `StateGraph` construction in LangGraph.

## 📚 Official Documentation

- [Graph API Overview](https://docs.langchain.com/oss/python/langgraph/graph-api) — Core concepts for `StateGraph`, nodes, edges, `START`, `END`, and schemas.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Practical guides for defining state, input/output schemas, `add_sequence`, `RetryPolicy`, and `CachePolicy`.
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart) — End-to-end starter graph built with `StateGraph`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level architectural overview of the LangGraph runtime.

## 🔎 API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete class and method signatures for `StateGraph`, `CompiledStateGraph`, and `langgraph.types`.
- [LangChain Academy](https://academy.langchain.com/) — Guided video courses covering `StateGraph` foundations and production patterns.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, release notes, and issue tracker.

## ⚠️ Current (`langgraph>=1.0.0`) vs. Deprecated APIs

| Area | Current (`>=1.0.0`) | Deprecated / Legacy | Notes |
| :--- | :--- | :--- | :--- |
| Runtime context schema | `StateGraph(State, context_schema=Ctx)` | `StateGraph(State, config_schema=Cfg)` | Use `context_schema` with `Runtime[Ctx]` for immutable per-run dependencies (DB clients, user IDs, feature flags). |
| Chat message graphs | `StateGraph(MessagesState)` or `Annotated[list[AnyMessage], add_messages]` | `MessageGraph` | `MessageGraph` is deprecated in favor of `StateGraph` with an explicit messages reducer. |
| Node retry config | `add_node("fn", fn, retry_policy=RetryPolicy(...))` | `retry=` keyword alias | `retry_policy` from `langgraph.types.RetryPolicy` is the canonical parameter name. |
| Node caching config | `add_node("fn", fn, cache_policy=CachePolicy(...))` + `compile(cache=...)` | Manual dict memoization inside nodes | Declarative caching operates cleanly at the Pregel runtime layer. |
| Prebuilt ReAct helper | `langchain.agents.create_agent` (for high-level agents) | `langgraph.prebuilt.create_react_agent` | Use the Graph API directly when building custom topologies and deterministic workflows. |

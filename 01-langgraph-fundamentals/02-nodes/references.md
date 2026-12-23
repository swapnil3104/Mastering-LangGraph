# References — Nodes

## Official Documentation

- [LangGraph Nodes](https://docs.langchain.com/oss/python/langgraph/graph-api#nodes) — Official specification for defining nodes, state/config/runtime parameters, and node policies.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Practical examples of sync/async nodes, `RetryPolicy`, `CachePolicy`, and `Runtime` context injection.
- [Thinking in LangGraph](https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph) — Guidance on decomposing workflows into single-responsibility nodes.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Overview of how nodes participate in durable execution.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Reference documentation for `StateGraph.add_node`, `Runtime`, `RetryPolicy`, and `CachePolicy`.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of `PregelNode` wrapping and retry handling.
- [LangChain Academy](https://academy.langchain.com/) — Video tutorials covering LangGraph node design patterns.

## Current (`>=1.0.0`) vs Deprecated APIs

| Feature | Current (`langgraph>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- | :--- |
| Node retry config | `add_node(..., retry_policy=RetryPolicy(...))` | `add_node(..., retry=RetryPolicy(...))` | `retry_policy` is the standard v1.0 parameter name. |
| Node input schema | `add_node(..., input_schema=NodeInput)` | `add_node(..., input=NodeInput)` | Renamed for consistency with `StateGraph(..., input_schema=...)`. |
| Typed runtime dependencies | `StateGraph(State, context_schema=Ctx)` + `runtime: Runtime[Ctx]` | `StateGraph(State, config_schema=Cfg)` + `config["configurable"]` | Keep `configurable` for run metadata like `thread_id`. |
| Node caching | `add_node(..., cache_policy=CachePolicy(...))` + `compile(cache=...)` | Ad-hoc manual dict caches | Managed automatically by the Pregel runtime. |

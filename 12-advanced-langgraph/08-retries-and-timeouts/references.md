# References — Retries and Timeouts

## Official Documentation

- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Configuring `RetryPolicy`, `CachePolicy`, and `InMemoryCache` on `StateGraph`.
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Combining node retries with checkpointing and task-level recovery.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Authoritative signatures for `RetryPolicy`, `CachePolicy`, and `InMemoryCache`.
- [LangChain Academy](https://academy.langchain.com/) — Production reliability patterns for LangGraph agents.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of retry execution in `langgraph/pregel/_retry.py`.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| Node retry config kwarg | `add_node(..., retry_policy=RetryPolicy(...))` | `add_node(..., retry=...)` (legacy parameter name) |
| Node cache config kwarg | `add_node(..., cache_policy=CachePolicy(...))` | Manual dict caching inside node functions |
| Policy imports | `from langgraph.types import RetryPolicy, CachePolicy` | Importing from internal `langgraph.pregel` modules |
| In-memory cache | `from langgraph.cache.memory import InMemoryCache` | Ad-hoc LRU decorators breaking graph state awareness |

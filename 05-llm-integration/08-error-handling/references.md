# References — Error Handling

## Official Documentation

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Node `RetryPolicy`, `retry_on`, backoff, and graph execution error semantics.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Durable execution and recovery.
- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models) — `timeout`, `max_retries`, `with_retry()`, and `with_fallbacks()`.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `langgraph.types.RetryPolicy` exact signature.
- [LangChain Academy](https://academy.langchain.com/) — Production reliability patterns.

## Current (`>=1.0.0`) vs Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Reason |
| :--- | :--- | :--- |
| `from langgraph.types import RetryPolicy` | Manual `while True: try/except` loops inside nodes | Native engine-level retry with backoff, jitter, and observability. |
| `model.with_fallbacks([backup])` | Ad-hoc nested `try/except` around every call | Clean, composable Runnable fallback chain. |
| Coordinated retries (`max_retries=0` on SDK + `RetryPolicy`) | Uncoordinated stacked retries | Prevents multiplied latency and API quota burn. |
| Explicit `retry_on` exception tuple | Bare `except Exception:` | Ensures permanent errors (`400/401`) fail fast. |

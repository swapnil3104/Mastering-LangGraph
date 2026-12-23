# References — Model Selection

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models) — `init_chat_model()`, `configurable_fields`, and provider capabilities.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Conditional routing and `RunnableConfig` propagation.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Multi-node orchestration concepts.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Graph execution and config specifications.
- [LangChain Academy](https://academy.langchain.com/) — Cost/latency optimization and routing courses.

## Current (`>=1.0.0`) vs Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Reason |
| :--- | :--- | :--- |
| `init_chat_model(..., configurable_fields=(...))` | `model.configurable_alternatives(...)` for simple provider swaps | Cleaner unified factory in LangChain `>=1.0.0`. |
| Centralized tier registry + `RunnableConfig` | Hardcoded model strings duplicated in every node | Single source of truth for upgrades and pricing. |
| Explicit allowlist validation on `configurable` | Passing raw request params straight into `init_chat_model()` | Prevents unauthorized cost/privacy bypasses. |

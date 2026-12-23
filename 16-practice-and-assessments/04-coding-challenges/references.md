# References — Coding Challenges

- [Testing LangGraph Apps](https://docs.langchain.com/oss/python/langgraph/test) — Deterministic unit and integration testing patterns.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Evaluator-optimizer, routing, and parallelization blueprints.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Reducers, `RetryPolicy`, `Command`, and `Send`.
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Handling failures and idempotency.

## Current (`>= 1.0.0`) vs Deprecated APIs

- **Current:** `RetryPolicy` passed to `add_node(..., retry_policy=...)` from `langgraph.types`.
- **Current:** `input_schema` / `output_schema` on `StateGraph(...)` (replaces deprecated `input` / `output`).

# References — Coding Challenges

## Official LangGraph Documentation

- [Testing LangGraph Apps](https://docs.langchain.com/oss/python/langgraph/test) — Deterministic unit and integration testing patterns, thread isolation, and mocking guidance.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Official evaluator-optimizer, routing, orchestrator-worker, and parallelization blueprints.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — State schemas, reducers, `RetryPolicy`, `Command`, `Send`, and `input_schema`/`output_schema`.
- [Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution) — Handling node failures, retries, checkpoints, and idempotent side effects.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Exact signatures for `StateGraph`, `CompiledStateGraph`, and `langgraph.types`.

## Additional Resources

- [LangChain Academy](https://academy.langchain.com/) — Guided courses covering graph design, debugging, and production reliability.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, test suites, and issue discussions.

## Current (`>= 1.0.0`) vs Deprecated APIs

| Deprecated / Legacy | Current (`>= 1.0.0`) | Notes |
| :--- | :--- | :--- |
| `StateGraph(..., input=..., output=...)` | `StateGraph(..., input_schema=..., output_schema=...)` | Explicit public contract filtering |
| `StateGraph(..., config_schema=...)` | `StateGraph(..., context_schema=...)` | Typed dependency injection via `Runtime[Context]` |
| `langgraph.prebuilt.create_react_agent` | `langchain.agents.create_agent` | Unified v1.0 agent API with middleware hooks |
| Manual retry loops around flaky nodes | `add_node(..., retry_policy=RetryPolicy(...))` | Built-in exponential backoff from `langgraph.types` |

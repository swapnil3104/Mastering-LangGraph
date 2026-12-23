# References — Agent Testing

## Official Documentation

- [LangGraph Testing Guide](https://docs.langchain.com/oss/python/langgraph/test) — Testing agents, fake models, and full conversation state transitions.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Agent loops, message state reducers (`add_messages`), and runtime limits.
- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability) — Capturing multi-step agent trajectories for inspection and regression testing.
- [LangSmith Home](https://docs.langchain.com/langsmith/home) — Datasets, trajectory evaluators, and automated agent experiments.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Reference for `ToolNode`, `tools_condition`, `add_messages`, and `GraphRecursionError`.
- [LangChain Academy](https://academy.langchain.com/) — Courses on building, testing, and evaluating tool-calling agents.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Upstream agent loop implementations and test patterns.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Current (`langgraph>=1.0.0` / `langchain>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- |
| `from langchain.agents import create_agent` or custom `StateGraph` + `ToolNode` | `langgraph.prebuilt.create_react_agent` | `create_react_agent` is deprecated in favor of `langchain.agents.create_agent` or explicit `StateGraph` loops. |
| `InMemorySaver` | `MemorySaver` | Standard in-memory checkpointer for deterministic agent tests. |
| `recursion_limit` in `RunnableConfig` | Manual global loop counters | Built-in safeguard raising `GraphRecursionError` on runaway agent cycles. |
| `LANGSMITH_TRACING` / `LANGSMITH_API_KEY` | `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY` | Legacy `LANGCHAIN_*` tracing vars are superseded by `LANGSMITH_*`. |

# References — Loops and Cycles

## Official LangGraph Documentation

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Creating cyclic edges, setting `recursion_limit`, and handling `GraphRecursionError`.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — Pregel superstep counting and cycle termination semantics.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Official Evaluator-Optimizer iterative loop pattern.

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `GraphRecursionError`, `RunnableConfig["recursion_limit"]`, and `add_conditional_edges`.
- [LangChain Academy](https://academy.langchain.com/) — Tutorials on cycles, retries, and agent loops.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and examples for cyclic graphs.

## Current (`>=1.0.0`) vs Legacy/Deprecated APIs

| Use (LangGraph `>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `config={"recursion_limit": N}` + explicit `max_attempts` exit | Unbounded loops relying on `GraphRecursionError` | Dual termination keeps production loops predictable and graceful. |
| `from langgraph.errors import GraphRecursionError` | Catching bare `Exception` | Catch the specific recursion error to handle runaway loops explicitly. |
| `RemainingSteps` (from `langgraph.managed`) when agents need remaining budget awareness | Guessing remaining steps externally | Optional v1.0 helper for budget-aware loops. |

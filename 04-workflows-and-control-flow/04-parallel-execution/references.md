# References — Parallel Execution

## Official LangGraph Documentation

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Static fan-out, fan-in lists (`add_edge(["a", "b"], "join")`), and custom state reducers.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — Pregel supersteps, `LastValue` vs reducer channels, and `InvalidUpdateError`.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Official Parallelization pattern (*sectioning* and *voting*).

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `StateGraph`, `InvalidUpdateError`, and reducer channel utilities.
- [LangChain Academy](https://academy.langchain.com/) — Hands-on parallelization and reducer exercises.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Runtime source code and tests for superstep merging.

## Current (`>=1.0.0`) vs Legacy/Deprecated APIs

| Use (LangGraph `>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `Annotated[list[str], operator.add]` | Mutating `state["items"].append(...)` | Pure reducers prevent race conditions and `InvalidUpdateError`. |
| `builder.add_edge(["a", "b"], "join")` | Manual polling flags in state | Native multi-predecessor fan-in waits cleanly for all upstream branches. |
| Custom non-mutating reducer `lambda a, b: {**a, **b}` | In-place `a.update(b); return a` | Protects checkpoint immutability and replay accuracy. |

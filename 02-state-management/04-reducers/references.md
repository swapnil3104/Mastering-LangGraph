# References — Reducers

## Official Documentation

- [LangGraph Graph API — Reducers](https://docs.langchain.com/oss/python/langgraph/graph-api#reducers) — Built-in `operator.add` and custom reducer definitions.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Parallel fan-out/fan-in patterns with reducers.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Channel APIs (`BinaryOperatorAggregate`, `LastValue`).
- [Python `operator` Module](https://docs.python.org/3/library/operator.html) — Standard operators (`add`, `or_`, `ior`, etc.).

## Learning Resources

- [LangChain Academy](https://academy.langchain.com/) — Deep dives on parallel execution and custom state reducers.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Channel folding implementation and reducer tests.

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current API (`langgraph>=1.0.0`) | Deprecated / Avoid | Notes |
| :--- | :--- | :--- | :--- |
| Declaring reducers | `Annotated[T, reducer_fn]` | Mutating `state` inside nodes | Declarative reducers are required for checkpoint integrity and parallel writes. |
| Chat message reducer | `add_messages` / `MessagesState` | `operator.add` for chat or `MessageGraph` | `add_messages` supports ID upsert and `RemoveMessage`. |
| Resetting reducer values | Custom sentinel reducer (or `Overwrite` in newer 1.x) | Manual checkpoint hacking | Keep reset semantics explicit inside the reducer or schema. |

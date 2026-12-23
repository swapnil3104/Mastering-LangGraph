# References — Edges

## Official Documentation

- [LangGraph Edges](https://docs.langchain.com/oss/python/langgraph/graph-api#edges) — Official guide to normal edges, conditional edges, fan-out, and fan-in joins.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Examples of parallel execution, `Send` map-reduce, `defer=True`, and `Command`.
- [Graph API Guide](https://docs.langchain.com/oss/python/langgraph/graph-api) — Reducers (`Annotated[..., operator.add]`) and how they interact with concurrent edges.
- [Thinking in LangGraph](https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph) — Best practices for modeling branching and parallel workflows.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Reference for `add_edge`, `add_conditional_edges`, `Command`, and `Send`.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of `NamedBarrierValue` and `EphemeralValue` edge channels.
- [LangChain Academy](https://academy.langchain.com/) — Guided exercises on parallelization and map-reduce graphs.

## Current (`>=1.0.0`) vs Deprecated APIs

| Feature | Current (`langgraph>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- | :--- |
| Barrier fan-in join | `builder.add_edge(["a", "b"], "merge")` | Manual state flags / counters | Compiles natively to `NamedBarrierValue`. |
| Conditional join | `add_node("merge", fn, defer=True)` | Unbounded manual polling | Fires once all active branches settle. |
| Dynamic fan-out | `from langgraph.types import Send` | Manual loop inside a single node | Enables parallel execution + checkpointing per item. |
| State update + route | `from langgraph.types import Command` | Separate node + trivial router boilerplate | Pair with `destinations=(...)` for Mermaid visualization. |
| Reducers for parallel writes | `Annotated[list[T], operator.add]` | Unannotated `list[T]` (fails on parallel write) | Prevents `InvalidUpdateError`. |

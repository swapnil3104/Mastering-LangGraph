# References — Subgraphs

## Official LangGraph Documentation

- [Using Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) — Shared vs transformed state schemas, nested streaming (`subgraphs=True`), persistence propagation, and `Command.PARENT`.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Composing nodes, schemas, and `Command`.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — Channels, reducers, and namespace scoping.

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `CompiledStateGraph`, `Command.PARENT`, and `stream(..., subgraphs=True)`.
- [LangChain Academy](https://academy.langchain.com/) — Multi-agent and subgraph architecture modules.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Subgraph examples and test suite.

## Current (`>=1.0.0`) vs Legacy/Deprecated APIs

| Use (LangGraph `>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `Command(goto="target", update={...}, graph=Command.PARENT)` | Raising custom exceptions to exit subgraphs | Official cross-boundary navigation API. |
| `graph.stream(data, stream_mode="updates", subgraphs=True)` | Manual print debugging inside child nodes | Yields `(namespace, update)` cleanly for nested graphs. |
| Wrapper node translating private child schema | Polluting parent state with every child scratchpad key | Prevents key collisions and reducer double-appending. |

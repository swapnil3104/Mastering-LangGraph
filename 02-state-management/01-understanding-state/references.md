# References — Understanding State

## Official LangGraph Documentation

- [LangGraph Graph API — State](https://docs.langchain.com/oss/python/langgraph/graph-api#state) — Core explanation of state schemas, channels, and state updates.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Practical how-to guide for building and running `StateGraph` workflows.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level architecture and Pregel-inspired execution model.
- [LangGraph Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — How state snapshots are checkpointed across super-steps.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete class and method signatures.

## Learning Resources

- [LangChain Academy](https://academy.langchain.com/) — Guided courses covering LangGraph state, memory, and agent design.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, release notes, and channel implementation details.

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current API (`langgraph>=1.0.0`) | Deprecated / Avoid | Notes |
| :--- | :--- | :--- | :--- |
| Runtime dependencies | `StateGraph(State, context_schema=Context)` | `config_schema=...` | Pass read-only dependencies via `context=...` at invoke time. |
| Checkpointer (in-memory) | `InMemorySaver` (`langgraph.checkpoint.memory`) | Older `MemorySaver` references | `InMemorySaver` is the recommended name in v1.0+. |
| Input/Output schemas | `input_schema=...`, `output_schema=...` | `input=...`, `output=...` | Explicit keyword arguments clarify boundary contracts. |
| Message-based graph | `StateGraph(MessagesState)` | `MessageGraph` | `StateGraph` is unified and extensible for all state designs. |

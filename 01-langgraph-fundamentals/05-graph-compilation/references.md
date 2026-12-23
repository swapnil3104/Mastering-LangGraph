# References — Graph Compilation

## Official Documentation

- [Compiling Your Graph](https://docs.langchain.com/oss/python/langgraph/graph-api#compiling-your-graph) — Compilation options, validation behavior, and `CompiledStateGraph` overview.
- [Persistence & Checkpointers](https://docs.langchain.com/oss/python/langgraph/persistence) — Thread IDs, `InMemorySaver`, persistent savers, `get_state()`, and `get_state_history()`.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Practical usage of `invoke`, `ainvoke`, `stream`, `batch`, and `recursion_limit`.
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart) — Starter guide showing end-to-end compile and invoke flow.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Module reference for `StateGraph.compile`, `CompiledStateGraph`, `InMemorySaver`, and `GraphRecursionError`.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of `Pregel` execution loop, streaming modes, and checkpointing.
- [LangChain Academy](https://academy.langchain.com/) — Guided courses covering compilation, streaming, and persistence.

## Current (`>=1.0.0`) vs Deprecated APIs

| Feature | Current (`langgraph>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- | :--- |
| In-memory checkpointer | `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` (alias) | `InMemorySaver` is the preferred v1.0 name. |
| Dynamic HITL pauses | `interrupt()` from `langgraph.types` | Relying solely on static `interrupt_before` / `interrupt_after` | Static compile-time breakpoints still work for simple pauses; `interrupt()` supports conditional prompts and payloads. |
| Runtime context | `invoke(..., context=AppContext(...))` | Passing dependencies inside `config["configurable"]` | Pair with `StateGraph(..., context_schema=AppContext)`. |
| Graph naming | `builder.compile(name="my_graph")` | Unlabeled anonymous graphs | Improves LangSmith traces and multi-graph debugging. |

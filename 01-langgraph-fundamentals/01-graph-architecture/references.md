# References — Graph Architecture

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level introduction to LangGraph's stateful graph model and durability guarantees.
- [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api) — Canonical specification of `StateGraph`, nodes, edges, reducers, and compilation.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Practical how-to guide for schemas, visualization, and graph patterns.
- [Thinking in LangGraph](https://docs.langchain.com/oss/python/langgraph/thinking-in-langgraph) — Architectural guide for decomposing workflows into nodes, state, and edges.
- [LangGraph Quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart) — End-to-end starter workflow using current v1.0 conventions.

## API Reference & Source

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Module reference for `StateGraph`, `CompiledStateGraph`, and `Pregel`.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, release notes, and channel/Pregel implementation details.
- [LangChain Academy](https://academy.langchain.com/) — Guided visual walkthroughs of LangGraph architecture and runtime concepts.

## Current (`>=1.0.0`) vs Deprecated APIs

| Feature | Current (`langgraph>=1.0.0`) | Legacy / Deprecated | Notes |
| :--- | :--- | :--- | :--- |
| State graph builder | `StateGraph(State, input_schema=..., output_schema=..., context_schema=...)` | `input=...`, `output=...`, `config_schema=...` | Use `*_schema` keyword names for clarity and v1.0 compatibility. |
| Message-centric graphs | `StateGraph(MessagesState)` | `MessageGraph()` | `MessageGraph` is deprecated; inherit from or pass `MessagesState`. |
| Runtime dependency injection | `context_schema=...` + `Runtime[Context]` | `config_schema=...` + `config["configurable"]` | Reserve `configurable` for runtime metadata like `thread_id`. |
| Visualization | `app.get_graph().draw_mermaid()` / `draw_ascii()` | Ad-hoc manual inspection | `draw_ascii()` requires optional `grandalf`. |
| In-memory checkpointer | `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` (alias) | `InMemorySaver` is the preferred v1.0 name. |

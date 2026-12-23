# References — Sequential Workflows

## Official LangGraph Documentation

- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Building `StateGraph` pipelines, adding nodes, `add_edge`, `add_sequence`, and `input_schema`/`output_schema`.
- [Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api) — Supersteps, channels, `START`/`END`, partial state updates, and compilation semantics.
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) — Prompt chaining (sequential LLM pipelines) and when to keep workflows deterministic.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level architecture of the LangGraph runtime.

## API Reference & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Signatures for `StateGraph`, `CompiledStateGraph`, `START`, `END`, `add_sequence`, `invoke`, and `stream`.
- [LangChain Academy](https://academy.langchain.com/) — Guided video modules covering graph construction and sequential pipelines.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code, release notes, and example notebooks.

## Current (`>=1.0.0`) vs Legacy/Deprecated APIs

| Use (LangGraph `>=1.0.0`) | Legacy / Avoid | Notes |
| :--- | :--- | :--- |
| `StateGraph(State, input_schema=In, output_schema=Out)` | `StateGraph(State, input=In, output=Out)` | `input_schema` and `output_schema` are the current v1.0 parameter names. |
| `builder.add_edge(START, "first")` / `builder.add_edge("last", END)` | `builder.set_entry_point("first")` / `builder.set_finish_point("last")` | Explicit `START`/`END` edges are consistent across sequential, conditional, and parallel graphs. |
| `builder.add_sequence([("a", a), ("b", b)])` | Manually chaining long identical linear segments | Preferred shorthand when steps have no intermediate branches. |
| `context_schema=MyContext` | `config_schema=MyConfig` | Use `context_schema` for immutable runtime context in v1.0+. |

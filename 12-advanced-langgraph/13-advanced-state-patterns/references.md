# References — Advanced State Patterns

## Official Documentation

- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Official guide covering `input_schema`, `output_schema`, private node state, subgraphs, and `Overwrite`.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — How checkpoints persist full internal state independently of `output_schema`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Architectural overview of modular graph composition.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Authoritative signatures for `StateGraph` and `Overwrite`.
- [LangChain Academy](https://academy.langchain.com/) — Guided exercises on subgraphs and multi-schema state design.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of `StateGraph` schema projection.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| Input / output projection schemas | `StateGraph(Overall, input_schema=In, output_schema=Out)` | `input=` / `output=` parameter aliases |
| Dependency injection schema | `context_schema=Ctx` + `Runtime[Ctx]` | `config_schema=Ctx` (deprecated) |
| Resetting reducer-backed scratch lists | `from langgraph.types import Overwrite` | Custom sentinel dicts inside reducers |
| In-memory checkpointer | `from langgraph.checkpoint.memory import InMemorySaver` | `MemorySaver` (alias; prefer `InMemorySaver`) |

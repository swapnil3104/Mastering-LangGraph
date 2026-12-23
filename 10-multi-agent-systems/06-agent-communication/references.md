# References — Agent Communication

## Official Documentation

- [LangGraph Graph API (Schemas, Reducers, Runtime Context)](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Official reference for `input_schema`, `output_schema`, `context_schema`, and custom reducers.
- [LangGraph Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) — Context isolation via private subgraph schemas.
- [LangChain Multi-Agent Overview](https://docs.langchain.com/oss/python/langchain/multi-agent) — Context engineering strategies across collaborating agents.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Checkpointing and serialization boundaries.

## API References & Learning Resources

- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangChain Academy](https://academy.langchain.com/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)

## Current (`>= 1.0.0`) vs. Deprecated APIs

| Use This (Current `>= 1.0.0`) | Instead Of (Deprecated / Legacy) | Notes |
| :--- | :--- | :--- |
| `input_schema=...` / `output_schema=...` | Legacy `input=...` / `output=...` kwargs | Explicit v1 schema boundary keyword names on `StateGraph`. |
| `context_schema=...` + `Runtime[Ctx]` | Packing static clients/flags inside `config["configurable"]` or state | Type-safe runtime dependency injection excluded from checkpoints. |
| Custom pure deduplicating reducer | Mutating state lists/dicts in place | Guarantees deterministic, idempotent parallel merges. |

# References — Custom Reducers

## Official Documentation

- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Official guide to `Annotated` state reducers, `BinaryOperatorAggregate`, and `Overwrite`.
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) — How reduced channel values are versioned and checkpointed.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Overview of LangGraph state schemas and channel semantics.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Authoritative signatures for `Overwrite` and channel APIs.
- [LangChain Academy](https://academy.langchain.com/) — Guided exercises on state reducers and parallel fan-in.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source implementation of `langgraph/channels/binop.py`.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Concern | Current (`langgraph>=1.0.0`) | Legacy / Deprecated |
| :--- | :--- | :--- |
| Bypassing a reducer for reset/replace | `from langgraph.types import Overwrite` | Custom sentinel dicts/markers inside reducer functions |
| Deep dict merge | Pure custom recursive merge reducer | `left.update(right)` in-place mutation (unsafe) |
| Parallel list accumulation | `Annotated[list[T], dedupe_or_add]` | Writing to plain `list[T]` (`InvalidUpdateError` on fan-out) |

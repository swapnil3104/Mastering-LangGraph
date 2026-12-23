# References — State Schema

## Official Documentation

- [LangGraph Graph API — Schema](https://docs.langchain.com/oss/python/langgraph/graph-api#schema) — Official comparison of `TypedDict`, `dataclass`, and Pydantic schemas.
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Practical usage examples for defining schemas with `StateGraph`.
- [Pydantic v2 Documentation](https://docs.pydantic.dev/latest/) — `Field`, `@field_validator`, `@model_validator`, and `ValidationError`.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — `StateGraph` constructor signature and typing generics.

## Learning Resources

- [LangChain Academy](https://academy.langchain.com/) — State schema patterns in real LangGraph applications.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Examples and test suites for `TypedDict`, `dataclass`, and Pydantic coercion.

## Current (`>=1.0.0`) vs Deprecated APIs

| Area | Current API (`langgraph>=1.0.0`) | Deprecated / Avoid | Notes |
| :--- | :--- | :--- | :--- |
| Schema arguments | `StateGraph(State, input_schema=In, output_schema=Out)` | `input=In, output=Out` | Use explicit `*_schema` kwargs when mixing schema styles. |
| Runtime context | `context_schema=Ctx` | `config_schema=Ctx` | Separate read-only runtime config from persistent state schema. |
| Pydantic version | Pydantic v2 (`@field_validator`, `model_dump`) | Pydantic v1 (`@validator`, `.dict()`) | LangGraph v1.0+ targets Pydantic v2 conventions. |

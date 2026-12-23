# References — Structured Output

## Official Documentation

- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output) — `with_structured_output()`, Pydantic/TypedDict/JSON Schema support, `method`, `strict`, and `include_raw`.
- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models) — Provider support matrix and invocation behavior.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Conditional edges driven by typed state fields.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Core architecture and persistence.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Authoritative API signatures.
- [LangChain Academy](https://academy.langchain.com/) — Guided structured-output and routing labs.

## Current (`>=1.0.0`) vs Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Reason |
| :--- | :--- | :--- |
| `model.with_structured_output(Schema, include_raw=True)` | `PydanticOutputParser` + prompt format instructions | Native schema enforcement is vastly more reliable and concise. |
| Pydantic v2 (`from pydantic import BaseModel, Field`) | Pydantic v1 (`langchain_core.pydantic_v1`) | LangChain `>=1.0.0` targets native Pydantic v2 directly. |
| `model.with_structured_output(..., method="json_schema")` | `StructuredOutputParser.from_response_schemas()` | Legacy prompt-based parser removed from recommended workflows. |
| `str(bundle["parsing_error"])` stored in state | Raw `Exception` objects in state | Keeps checkpoints cleanly serializable. |

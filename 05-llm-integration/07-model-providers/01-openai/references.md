# References — OpenAI Integration

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models) — `init_chat_model("openai:...")` and `ChatOpenAI` usage.
- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output) — `strict=True` JSON schema mode.
- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages) — `usage_metadata`, `input_token_details`, and `output_token_details`.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Node retries and streaming.

## Current (`>=1.0.0`) vs Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Reason |
| :--- | :--- | :--- |
| `from langchain_openai import ChatOpenAI` | `from langchain.chat_models import ChatOpenAI` | Split provider package. |
| `ChatOpenAI` / `init_chat_model("openai:...")` | `langchain_openai.OpenAI` text completion wrapper | Legacy completions API lacks chat roles & native tool calling. |
| `with_structured_output(Schema, method="json_schema", strict=True)` | Prompt-only JSON parsing | Native constrained decoding guarantees schema shape. |

# References — Google Gemini Integration

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models) — `init_chat_model("google_genai:...")` and `ChatGoogleGenerativeAI`.
- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages) — Multimodal content blocks and normalized `usage_metadata`.
- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output) — Schema-guided extraction.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Conditional safety/refusal routing.

## Current (`>=1.0.0`) vs Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Reason |
| :--- | :--- | :--- |
| `from langchain_google_genai import ChatGoogleGenerativeAI` | Legacy PaLM / `ChatGooglePalm` wrappers | Deprecated; Gemini is the active API. |
| `init_chat_model("google_genai:gemini-2.5-flash")` | Raw `google.generativeai` inside nodes | Keeps LangGraph nodes provider-agnostic. |
| Standard `content=[{"type": "text", ...}, ...]` blocks | Vendor-only raw payload dicts | Portable across OpenAI & Gemini. |

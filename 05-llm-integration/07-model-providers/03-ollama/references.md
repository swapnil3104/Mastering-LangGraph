# References — Ollama Integration

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models) — `init_chat_model("ollama:...")` and `ChatOllama`.
- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output) — Structured output caveats for smaller local models.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Orchestration patterns.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Error handling and node design.
- [Ollama](https://ollama.com/) — Local runtime downloads and model library.

## Current (`>=1.0.0`) vs Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Reason |
| :--- | :--- | :--- |
| `from langchain_ollama import ChatOllama` | `from langchain_community.chat_models import ChatOllama` | Standalone maintained package. |
| `init_chat_model("ollama:llama3.2")` | Legacy `Ollama()` text completion wrapper | Chat/tool-native API. |
| Explicit `num_ctx` & `keep_alive` | Relying on tiny implicit defaults | Prevents silent truncation and cold-start thrashing. |

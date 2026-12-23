# References — Model Providers

## Official Documentation

- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models) — Supported provider prefixes, `init_chat_model()`, and unified interface.
- [LangChain Structured Output](https://docs.langchain.com/oss/python/langchain/structured-output) — Cross-provider schema enforcement behavior.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Orchestration independent of model vendor.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Injecting chat models into `StateGraph`.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — API reference.
- [LangChain Academy](https://academy.langchain.com/) — Multi-provider workflows.

## Subtopic Guides

- [01 — OpenAI](./01-openai/references.md)
- [02 — Google Gemini](./02-google-gemini/references.md)
- [03 — Ollama](./03-ollama/references.md)

## Current (`>=1.0.0`) vs Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Reason |
| :--- | :--- | :--- |
| `langchain-openai` (`ChatOpenAI`) | `from langchain.chat_models import ChatOpenAI` | Split into dedicated provider packages in LangChain `>=0.2/1.0`. |
| `langchain-google-genai` (`ChatGoogleGenerativeAI`) | `google-generativeai` raw glue or legacy PaLM wrappers | Current official LangChain Gemini integration. |
| `langchain-ollama` (`ChatOllama`) | `langchain_community.chat_models.ChatOllama` | Graduated to standalone maintained `langchain-ollama` package. |
| `init_chat_model("provider:model")` | Custom `if/elif` chains inside every node | Keeps vendor logic centralized and declarative. |

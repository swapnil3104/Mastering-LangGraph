# References — Prompt Templates

## Official Documentation

- [LangChain Messages](https://docs.langchain.com/oss/python/langchain/messages) — Role-tagged messages, content blocks, and chat formatting.
- [LangChain Chat Models](https://docs.langchain.com/oss/python/langchain/models) — Invoking chat models with message lists and `PromptValue`.
- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Passing state and `RunnableConfig` into prompt-building nodes.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — High-level stateful workflow design.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Graph and node execution signatures.
- [LangChain Academy](https://academy.langchain.com/) — Practical prompt & graph patterns.

## Current (`>=1.0.0`) vs Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Reason |
| :--- | :--- | :--- |
| `from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder` | `from langchain.prompts import ...` | Canonical core import in LangChain `>=1.0.0`. |
| `ChatPromptTemplate` + `BaseChatModel` inside a LangGraph node | `LLMChain(llm=..., prompt=...)` | `LLMChain` is deprecated/removed; use LCEL or graph nodes. |
| `("placeholder", "{history}")` / `MessagesPlaceholder(..., optional=True)` | Manual transcript string concatenation | Preserves role boundaries and tool-call metadata. |
| Variable binding for untrusted input | Pre-formatting user text with f-strings | Prevents brace/template-injection bugs. |

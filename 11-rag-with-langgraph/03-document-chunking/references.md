# References — Document Chunking

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag) — Official guidance on text splitting and indexing.
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Conditional routing and state schemas in `StateGraph`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — LangGraph execution architecture.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Complete LangGraph Python API reference.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source code and examples.
- [LangChain Academy](https://academy.langchain.com/) — Guided courses on RAG and LangGraph.

## Related Reading

- Anthropic (2024), *Introducing Contextual Retrieval* — Shows how prepending chunk-level context reduces retrieval failures.
- [CRAG Paper (arXiv:2401.15884)](https://arxiv.org/abs/2401.15884) — Includes knowledge refinement by decomposing retrieved passages into focused strips.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Notes |
| :--- | :--- | :--- |
| `langchain_text_splitters` (`RecursiveCharacterTextSplitter`, `MarkdownHeaderTextSplitter`) | `langchain.text_splitter` | Text splitters live in the dedicated `langchain-text-splitters` package. |
| Token-based `from_tiktoken_encoder` / tokenizer length functions | Unchecked character-count guesses on code corpora | Prevents silent embedding truncation on dense tokens. |
| `langgraph.graph.StateGraph` routing by `metadata["format"]` | One-size-fits-all splitter inside monolithic scripts | Lets Markdown, code, and prose each use their best splitter. |

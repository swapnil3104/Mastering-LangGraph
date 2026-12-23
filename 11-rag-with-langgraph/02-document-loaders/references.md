# References — Document Loaders

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag) — Document abstraction, loading, and indexing pipeline guide.
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api) — Building stateful ingestion and branching workflows with `StateGraph`.
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview) — Core execution model and durability features.
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/) — Graph construction and runtime API signatures.
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph) — Source and issue tracker.
- [LangChain Academy](https://academy.langchain.com/) — Hands-on LangGraph & RAG courses.

## Standards & Python Utilities

- Python `hashlib` — SHA-256 content digests for idempotent ingestion and deduplication.
- Python `unicodedata` — `NFKC` canonicalization for PDF and web text artifacts.
- Python `html.parser` — Streaming tag extraction without external dependencies.

## Current (`>=1.0.0`) vs. Deprecated APIs

| Use (Current `>=1.0.0`) | Avoid (Legacy / Deprecated) | Notes |
| :--- | :--- | :--- |
| `langchain_core.documents.Document` | Ad-hoc dicts missing `metadata` | Unified structure across loaders, splitters, vector stores, and retrievers. |
| `langchain_core.document_loaders.BaseLoader` (`lazy_load`) | Monolithic scripts reading whole corpora into RAM | Keeps memory bounded and composes cleanly with batch pipelines. |
| Dedicated integration packages (`langchain-community`, provider loaders) | Legacy `langchain.document_loaders` re-exports | Imports were modularized out of core `langchain` prior to `1.0.0`. |
| `langgraph.graph.StateGraph` for orchestration + quarantine | Legacy `RetrievalQA` / monolithic index scripts | Gives explicit error isolation, retries, and observability per stage. |

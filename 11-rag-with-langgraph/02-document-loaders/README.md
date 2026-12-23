# 02 — Document Loaders

> Part of [11 — RAG with LangGraph](../README.md).

## Overview

A RAG system is only as accurate as the text entering its index. This lesson covers **Document Loaders**, structured text extraction, metadata provenance, normalization, deduplication, and building a fault-tolerant **LangGraph ingestion pipeline** that safely routes valid, duplicate, and unreadable records.

## Learning Objectives

- Understand how `Document(page_content, metadata)` standardizes heterogeneous sources (Markdown, JSON, CSV, HTML, PDFs).
- Capture essential provenance metadata (`source`, `doc_id`, `content_type`, `content_hash`, `updated_at`, `loader`).
- Handle malformed files, encoding errors, empty extracts, and duplicate content gracefully inside a LangGraph `StateGraph`.
- Distinguish eager loading (`load()`) from streaming/lazy loading (`lazy_load()`) for large corpora.

## Prerequisites

- Completion of [01 — RAG Fundamentals](../01-rag-fundamentals/README.md).
- Basic Python file/string handling (`hashlib`, `csv`, `json`, `re`, `html.parser` or dataclasses).
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Raw payload extraction across Markdown, CSV, JSON, and HTML-like sources.
- Metadata schema design for downstream filtering, ACLs, and citations.
- Text normalization (whitespace cleanup, line-ending normalization, boilerplate stripping).
- SHA-256 content hashing for incremental ingestion and deduplication.
- Dead-letter quarantine for failed or empty records inside a `StateGraph`.

## Navigation Table

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section study notes covering loader architecture, pitfalls, and interview Q&A |
| [code/01_document_loaders.py](./code/01_document_loaders.py) | Runnable offline multi-format LangGraph ingestion & deduplication workflow |
| [references.md](./references.md) | Official LangChain/LangGraph document loader documentation and API version notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) paying close attention to metadata design, normalization, and error quarantine.
2. Run [code/01_document_loaders.py](./code/01_document_loaders.py) to watch Markdown, JSON, CSV, HTML, duplicate, and broken records flow through the graph.
4. Move on to [03 — Document Chunking](../03-document-chunking/README.md).

## Run Command

```bash
python 11-rag-with-langgraph/02-document-loaders/code/01_document_loaders.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add a plain-text log loader and verify its metadata fields and normalized output.
- **Intermediate:** Implement section-title extraction for Markdown documents and attach `heading_path` metadata.
- **Advanced:** Add a retry-and-quarantine node with structured error reasons (`parse_error`, `empty_content`, `duplicate_hash`).

Expected outcome: you can build resilient, incremental, metadata-rich ingestion pipelines orchestrated by LangGraph.

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

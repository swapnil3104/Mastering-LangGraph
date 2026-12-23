# 03 — Document Chunking

> Part of [11 — RAG with LangGraph](../README.md).

## Overview

Documents are rarely the right size for retrieval. Too large, and embeddings dilute specific facts while bloating prompt budgets; too small, and sentences lose the context needed to make sense. This lesson explores **Document Chunking** strategies—fixed-size, recursive separator, Markdown/heading-aware, and overlap sizing—implemented inside a **LangGraph `StateGraph`** with automatic quality checks.

## Learning Objectives

- Compare fixed-size, recursive character, structure/heading-aware, and semantic chunking trade-offs.
- Explain why chunk **overlap** prevents boundary cuts from breaking cross-sentence answers.
- Preserve rich provenance metadata (`parent_doc_id`, `chunk_index`, `section_heading`, `char_start`, `char_end`) on every chunk.
- Implement and inspect multiple chunking strategies side by side inside a LangGraph workflow.

## Prerequisites

- Completion of [02 — Document Loaders](../02-document-loaders/README.md).
- Familiarity with Python string slicing, regex, and `TypedDict` state schemas.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Chunk size vs. recall/precision trade-offs.
- Chunk overlap and boundary preservation.
- Recursive separator hierarchies (`\n\n`, `\n`, `. `, `" "`, `""`).
- Heading-aware (Markdown) chunking and context enrichment.
- Parent-child / small-to-big retrieval concepts.

## Navigation Table

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section study notes on chunking algorithms, trade-offs, and interview Q&A |
| [code/01_document_chunking.py](./code/01_document_chunking.py) | Runnable offline LangGraph workflow comparing fixed, recursive, and Markdown-aware chunkers |
| [references.md](./references.md) | Official LangChain/LangGraph docs and API version notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) paying special attention to the strategy comparison table and overlap guidance.
2. Run [code/01_document_chunking.py](./code/01_document_chunking.py) and compare chunk counts and boundary cleanliness across the three strategies.
4. Continue to [04 — Embeddings](../04-embeddings/README.md).

## Run Command

```bash
python 11-rag-with-langgraph/03-document-chunking/code/01_document_chunking.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Tune `chunk_size` and `chunk_overlap` and inspect how chunk count and mid-word splits change.
- **Intermediate:** Implement a sentence-boundary chunker that never breaks a sentence in half unless it exceeds `chunk_size`.
- **Advanced:** Add parent-child chunk mapping (`parent_chunk_id`) so small child chunks retrieve their larger parent section for generation.

Expected outcome: you can choose, implement, and evaluate chunking strategies matched to your corpus structure.

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

# 04 — Embeddings

> Part of [11 — RAG with LangGraph](../README.md).

## Overview

Embeddings translate variable-length text into fixed-length numeric vectors where geometric closeness reflects semantic or lexical similarity. This lesson covers **dense vs. sparse embeddings**, L2 normalization, similarity metrics (**cosine**, **dot product**, **Euclidean/L2**), batching, deterministic caching, and model-version safety inside a **LangGraph `StateGraph`**.

## Learning Objectives

- Distinguish dense neural embeddings from sparse lexical representations (TF-IDF / BM25 / hashed bags of words).
- Compare cosine similarity, dot product, and Euclidean distance and explain when L2 normalization makes them equivalent.
- Implement a deterministic embedding pipeline with content-hash caching and model-version tagging inside LangGraph.
- Avoid silent retrieval collapse caused by mixing incompatible embedding spaces.

## Prerequisites

- Completion of [03 — Document Chunking](../03-document-chunking/README.md).
- Basic linear algebra (vectors, dot product, Euclidean norm).
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Dense vs. sparse vector spaces and dimensionality.
- L2 normalization and unit-sphere geometry.
- Cosine similarity, dot product, and L2 distance.
- Batch embedding and content-hash caching.
- Embedding model versioning and re-indexing triggers.

## Navigation Table

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section study notes on embedding geometry, metrics, caching, and interview Q&A |
| [code/01_embeddings.py](./code/01_embeddings.py) | Runnable offline LangGraph embedding, caching, and cosine-vs-dot-vs-L2 comparison pipeline |
| [references.md](./references.md) | Official LangChain/LangGraph docs and API version notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on similarity metrics and caching/versioning rules.
2. Run [code/01_embeddings.py](./code/01_embeddings.py) to observe cache hits on repeated runs and verify mathematical equivalence on unit vectors.
4. Move to [05 — Vector Databases](../05-vector-databases/README.md).

## Run Command

```bash
python 11-rag-with-langgraph/04-embeddings/code/01_embeddings.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add new query-document pairs and inspect cosine vs. dot vs. L2 scores for unit-normalized vectors.
- **Intermediate:** Add a `model_version` field to the cache key so switching embedding models automatically invalidates stale cached vectors.
- **Advanced:** Implement Matryoshka-style prefix truncation + re-normalization and measure how rank order changes across dimensions (`64 -> 32 -> 16`).

Expected outcome: you can design fast, cached, version-safe embedding nodes for LangGraph RAG pipelines.

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

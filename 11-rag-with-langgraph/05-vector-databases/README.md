# 05 — Vector Databases

> Part of [11 — RAG with LangGraph](../README.md).

## Overview

Once chunks are embedded into vectors, you need a store that supports **fast similarity lookup**, **idempotent upserts**, **deletions**, **tenant/namespace isolation**, and **metadata pre-filtering**. This lesson explains how vector databases work under the hood (exact flat scan vs. HNSW/IVF ANN indexes) and builds an offline, thread-safe in-memory vector store integrated into a **LangGraph `StateGraph`**.

## Learning Objectives

- Compare exact k-NN flat search against Approximate Nearest Neighbor (ANN) indexes (HNSW, IVF, PQ).
- Explain why **metadata pre-filtering** is required for strict ACL/tenant isolation and recall preservation.
- Implement idempotent `upsert`, `delete`, namespace isolation, and pre-filtered similarity search.
- Wire indexing and queried-lookup operations cleanly inside LangGraph nodes.

## Prerequisites

- Completion of [04 — Embeddings](../04-embeddings/README.md).
- Understanding of cosine similarity, L2 normalization, and metadata provenance.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Exact flat search vs. ANN (HNSW, IVF, Product Quantization).
- Pre-filtering vs. post-filtering for metadata and tenant ACLs.
- Idempotent upserts using deterministic `chunk_id` keys.
- Namespaces / collections and safe deletions (avoiding ghost chunks).
- Recall vs. latency vs. memory trade-offs.

## Navigation Table

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section study notes on ANN indexing, filtering, namespaces, and interview Q&A |
| [code/01_vector_databases.py](./code/01_vector_databases.py) | Runnable offline LangGraph upsert, delete, namespace-isolated, and pre-filtered vector store |
| [references.md](./references.md) | Official LangChain/LangGraph docs and API version notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on pre-filtering vs. post-filtering and HNSW/IVF trade-offs.
2. Run [code/01_vector_databases.py](./code/01_vector_databases.py) to verify upsert idempotency, deletions, tenant isolation, and metadata filters.
4. Proceed to [06 — Retrieval Workflows](../06-retrieval-workflows/README.md).

## Run Command

```bash
python 11-rag-with-langgraph/05-vector-databases/code/01_vector_databases.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add records across two namespaces (`"eng"` and `"hr"`) and confirm queries in `"eng"` never leak `"hr"` chunks.
- **Intermediate:** Support range metadata filters (e.g., `min_year: int`) in `search()` alongside exact-match filters.
- **Advanced:** Add a `batch_delete_by_source(source)` method and simulate a document update verifying zero stale ghost chunks remain.

Expected outcome: you understand vector store architecture, filtering correctness, and lifecycle hygiene for production RAG.

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

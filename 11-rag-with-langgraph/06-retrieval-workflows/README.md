# 06 — Retrieval Workflows

> Part of [11 — RAG with LangGraph](../README.md).

## Overview

Single-shot dense similarity search often misses exact identifiers, returns redundant near-duplicates, or ranks weakly relevant chunks ahead of the best evidence. This lesson teaches multi-stage **Retrieval Workflows** inside LangGraph—**query expansion**, parallel **hybrid search** (sparse lexical BM25 + dense vector), **Reciprocal Rank Fusion (RRF)**, **Maximal Marginal Relevance (MMR)** diversity selection, and **reranking**.

## Learning Objectives

- Combine lexical (BM25) and dense vector retrievers using rank-based **Reciprocal Rank Fusion (RRF)**.
- Explain why rank fusion outperforms naive raw-score addition across incompatible scales.
- Apply **query expansion / multi-query** strategies to improve recall on ambiguous phrasing.
- Use **reranking** and **MMR** to balance relevance with diversity before generation.

## Prerequisites

- Completion of [04 — Embeddings](../04-embeddings/README.md) and [05 — Vector Databases](../05-vector-databases/README.md).
- Understanding of cosine similarity and LangGraph `StateGraph`.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- BM25 lexical scoring (term saturation + length normalization).
- Hybrid retrieval (sparse + dense parallel branches).
- Reciprocal Rank Fusion: $\text{RRF}(d) = \sum_{r} \frac{1}{k + \text{rank}_r(d)}$.
- Multi-query expansion and deduplication.
- Reranking and MMR diversity filtering.

## Navigation Table

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section study notes on hybrid retrieval, RRF, MMR, reranking, and interview Q&A |
| [code/01_retrieval_workflows.py](./code/01_retrieval_workflows.py) | Runnable offline LangGraph hybrid BM25 + dense vector + RRF + MMR reranking workflow |
| [references.md](./references.md) | Official LangChain/LangGraph docs and API version notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on BM25, RRF math, and reranking latency trade-offs.
2. Run [code/01_retrieval_workflows.py](./code/01_retrieval_workflows.py) to observe how RRF combines exact-code BM25 hits with semantic dense hits and how MMR drops near-duplicates.
4. Move on to [07 — Agentic RAG](../07-agentic-rag/README.md).

## Run Command

```bash
python 11-rag-with-langgraph/06-retrieval-workflows/code/01_retrieval_workflows.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add an error-code query (e.g., `ERR-429`) and compare BM25 rank, dense rank, and fused RRF rank.
- **Intermediate:** Add weighted RRF (`w_bm25`, `w_dense`) and tune weights for keyword-heavy vs. conceptual queries.
- **Advanced:** Add a multi-query expansion node generating 2–3 query variants and fusing all rankings through RRF with deduplication.

Expected outcome: you can architect high-recall, low-redundancy retrieval pipelines ready for production RAG.

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)

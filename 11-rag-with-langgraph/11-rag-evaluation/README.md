# 11 — RAG Evaluation

> Part of [11 — RAG with LangGraph](../README.md).

## Overview

You cannot improve a RAG pipeline by eyeballing three chat transcripts. Changing `chunk_size`, switching embedding models, adding RRF, or tightening a CRAG threshold can quietly boost one query while breaking ten others. This lesson builds a rigorous, **two-layer RAG evaluation framework** inside LangGraph measuring **retrieval quality** (`Recall@K`, `Precision@K`, `MRR`, `Hit Rate`) separately from **generation quality** (`Faithfulness`, `Answer Relevance`, `Citation Validity`) with automated **CI release gates**.

## Learning Objectives

- Separate **retrieval evaluation** from **generation evaluation** to pinpoint root causes quickly.
- Compute `Hit Rate@K`, `Recall@K`, `Precision@K`, and `MRR` deterministically against a golden dataset.
- Measure `Faithfulness` (groundedness), `Answer Relevance`, and **citation accuracy** (valid + supporting `[doc_id]` tags).
- Implement an automated pass/fail regression gate node inside a LangGraph `StateGraph`.

## Prerequisites

- Completion of [01 — RAG Fundamentals](../01-rag-fundamentals/README.md) through [10 — Self-RAG](../10-self-rag/README.md).
- Basic statistics (means, thresholds, ratios).
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- The RAG Triad: Context Relevance, Groundedness/Faithfulness, and Answer Relevance.
- Golden evaluation datasets (`question`, `relevant_doc_ids`, `expected_facts`).
- Retrieval metrics: `Recall@K`, `Precision@K`, `Hit Rate@K`, `MRR`.
- Generation & citation metrics: `Faithfulness`, `Answer Relevance`, `Citation Precision`.
- Regression testing and release gates in CI/CD.

## Navigation Table

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section study notes on RAG metrics, golden sets, judge bias, CI gates, and interview Q&A |
| [code/01_rag_evaluation.py](./code/01_rag_evaluation.py) | Runnable offline LangGraph RAG evaluation harness computing retrieval, faithfulness, citation & CI gate checks |
| [references.md](./references.md) | Official LangGraph/LangChain docs and API version notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) paying close attention to metric formulas and the retrieval-vs-generation diagnostic matrix.
2. Run [code/01_rag_evaluation.py](./code/01_rag_evaluation.py) to inspect per-sample metrics, aggregate scores, and CI gate decisions for both passing and failing runs.
4. Return to the [11 — RAG with LangGraph module overview](../README.md) or proceed to [12 — Advanced LangGraph](../../12-advanced-langgraph/README.md).

## Run Command

```bash
python 11-rag-with-langgraph/11-rag-evaluation/code/01_rag_evaluation.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add two golden test cases (including one multi-doc question requiring 2 `relevant_doc_ids`) and inspect how `Recall@K` and `MRR` respond.
- **Intermediate:** Implement **NDCG@K** alongside `MRR` inside `score_retrieval_node` and validate it on known ranked permutations.
- **Advanced:** Add a comparative A/B evaluation mode comparing two runs (`baseline` vs. `candidate`) and failing the gate if *any* metric regresses by more than `0.05`.

Expected outcome: you can objectively benchmark, debug, and gate every RAG change before deploying to production.

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)

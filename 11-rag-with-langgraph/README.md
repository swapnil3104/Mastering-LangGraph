# 11 — RAG with LangGraph

> **Status:** Complete — All 11 subtopics include comprehensive notes, runnable offline LangGraph (`>=1.0.0`) examples, exercises, and curated references.

Build reliable, inspectable **Retrieval-Augmented Generation (RAG)** pipelines with **LangGraph**—progressing from foundational ingestion, chunking, embeddings, and vector search to stateful **Agentic RAG**, **Adaptive RAG**, **Corrective RAG (CRAG)**, **Self-RAG**, and quantitative **RAG Evaluation**.

## Overview

Naive linear RAG chains (`retrieve -> prompt -> LLM`) break down when queries are ambiguous, retrieved chunks are irrelevant, corpora are stale, or generated answers drift from source evidence. Modeling RAG as a **LangGraph `StateGraph`** turns retrieval into an explicit, stateful workflow with typed state, conditional routing, retry budgets, tool-calling loops, groundedness grading, and observable traces.

All runnable examples in this module use deterministic, offline, in-memory components (pure Python TF-IDF / cosine similarity, fake loaders, graders, and generators) alongside current `langgraph>=1.0.0` APIs so you can study and test graph control flow with **zero API keys**, **zero network calls**, and **zero heavy vector-database installs**.

## Learning Objectives

By completing this module, you will be able to:

- Explain the end-to-end RAG lifecycle across indexing (load, chunk, embed, store) and querying (retrieve, augment, generate, verify).
- Model document ingestion, chunking, embedding, and vector retrieval pipelines as typed, inspectable LangGraph workflows.
- Implement hybrid retrieval, metadata filtering, query rewriting, and reranking steps inside a `StateGraph`.
- Build cyclical **Agentic RAG**, **Adaptive RAG**, **Corrective RAG (CRAG)**, and **Self-RAG** architectures with bounded retries and safe fallbacks.
- Measure retrieval and generation quality using recall, precision, MRR, faithfulness, answer relevance, and citation grounding metrics.

## Prerequisites

- Completion of earlier LangGraph fundamentals (`StateGraph`, `START`/`END`, typed state, conditional edges, and reducers).
- Comfort with Python 3.10+, type hints (`TypedDict`, `Literal`, dataclasses), and basic vector math (dot product, cosine similarity).
- Python packages for running the offline scripts: `langgraph>=1.0.0` (which pulls in `langchain-core`). Optional integrations (`langchain>=1.0.0`, `langchain-community`, `langchain-text-splitters`, provider SDKs, vector stores) are referenced in the notes for production deployment.

## Architecture: Progressive RAG Loop in LangGraph

```mermaid
flowchart TD
    subgraph Indexing["Offline Indexing Pipeline"]
        L["02 Load Documents"] --> C["03 Chunk Text"]
        C --> E["04 Compute Embeddings"]
        E --> V["05 Vector & Lexical Store"]
    end

    subgraph Runtime["Stateful Runtime Graph"]
        Q["User Query"] --> RT["08 Adaptive Route"]
        RT -- "Simple / Direct" --> GEN["Generate Answer"]
        RT -- "Local KB" --> RET["06 Retrieve & Rerank"]
        RT -- "External / Fresh" --> WEB["Web / Fallback Search"]
        RET --> GR{"09 CRAG: Docs Relevant?"}
        GR -- "Yes" --> GEN
        GR -- "Ambiguous / No" --> RW["07 Rewrite Query / Fallback"]
        RW --> RET
        RW --> WEB
        WEB --> GEN
        GEN --> SR{"10 Self-RAG: Grounded & Useful?"}
        SR -- "Pass" --> EV["11 Evaluate & Return with Citations"]
        SR -- "Retry (budget left)" --> GEN
        SR -- "Budget exhausted" --> FB["Safe Abstention / Escalate"]
    end

    V -.-> RET
```

## Subtopic Navigation

| # | Subtopic | Focus | Key Artifacts |
| :---: | :--- | :--- | :--- |
| 01 | [01-rag-fundamentals](./01-rag-fundamentals/README.md) | Core RAG lifecycle, indexing vs runtime, grounding, and minimal `StateGraph` RAG | [notes.md](./01-rag-fundamentals/notes.md) • [code](./01-rag-fundamentals/code/01_rag_fundamentals.py) • [refs](./01-rag-fundamentals/references.md) |
| 02 | [02-document-loaders](./02-document-loaders/README.md) | Extracting text, structured metadata, provenance, and normalization across formats | [notes.md](./02-document-loaders/notes.md) • [code](./02-document-loaders/code/01_document_loaders.py) • [refs](./02-document-loaders/references.md) |
| 03 | [03-document-chunking](./03-document-chunking/README.md) | Fixed-size, recursive, markdown-aware, and semantic chunking with overlap | [notes.md](./03-document-chunking/notes.md) • [code](./03-document-chunking/code/01_document_chunking.py) • [refs](./03-document-chunking/references.md) |
| 04 | [04-embeddings](./04-embeddings/README.md) | Dense & sparse vectors, normalization, cosine/dot/L2 similarity, batching, caching | [notes.md](./04-embeddings/notes.md) • [code](./04-embeddings/code/01_embeddings.py) • [refs](./04-embeddings/references.md) |
| 05 | [05-vector-databases](./05-vector-databases/README.md) | In-memory & ANN indexing (HNSW/IVF), metadata filtering, upsert/idempotency, namespaces | [notes.md](./05-vector-databases/notes.md) • [code](./05-vector-databases/code/01_vector_databases.py) • [refs](./05-vector-databases/references.md) |
| 06 | [06-retrieval-workflows](./06-retrieval-workflows/README.md) | Hybrid search (BM25 + dense), Reciprocal Rank Fusion, MMR, query expansion, reranking | [notes.md](./06-retrieval-workflows/notes.md) • [code](./06-retrieval-workflows/code/01_retrieval_workflows.py) • [refs](./06-retrieval-workflows/references.md) |
| 07 | [07-agentic-rag](./07-agentic-rag/README.md) | Retrieval as a tool, retrieve-or-respond decisions, query rewriting, bounded loops | [notes.md](./07-agentic-rag/notes.md) • [code](./07-agentic-rag/code/01_agentic_rag.py) • [refs](./07-agentic-rag/references.md) |
| 08 | [08-adaptive-rag](./08-adaptive-rag/README.md) | Dynamic query classification & routing across direct, vector, keyword, and web paths | [notes.md](./08-adaptive-rag/notes.md) • [code](./08-adaptive-rag/code/01_adaptive_rag.py) • [refs](./08-adaptive-rag/references.md) |
| 09 | [09-corrective-rag](./09-corrective-rag/README.md) | Document relevance grading, Correct/Ambiguous/Incorrect triage, web fallback & refinement | [notes.md](./09-corrective-rag/notes.md) • [code](./09-corrective-rag/code/01_corrective_rag.py) • [refs](./09-corrective-rag/references.md) |
| 10 | [10-self-rag](./10-self-rag/README.md) | Reflection gates for retrieval need, relevance, hallucination/groundedness, and usefulness | [notes.md](./10-self-rag/notes.md) • [code](./10-self-rag/code/01_self_rag.py) • [refs](./10-self-rag/references.md) |
| 11 | [11-rag-evaluation](./11-rag-evaluation/README.md) | Retrieval metrics (Recall@K, Precision@K, MRR, NDCG), faithfulness, citations, CI gates | [notes.md](./11-rag-evaluation/notes.md) • [code](./11-rag-evaluation/code/01_rag_evaluation.py) • [refs](./11-rag-evaluation/references.md) |

## Recommended Learning Sequence

1. **Data & Retrieval Foundations (01–05):** Read `01-rag-fundamentals` through `05-vector-databases` in order to master document provenance, chunk boundaries, embedding geometry, and filtered vector storage.
2. **Production Retrieval Quality (06):** Complete `06-retrieval-workflows` to combine lexical and semantic signals with Reciprocal Rank Fusion (RRF) and reranking.
3. **Stateful & Self-Correcting Graphs (07–10):** Progress through `07-agentic-rag`, `08-adaptive-rag`, `09-corrective-rag`, and `10-self-rag` to add tool-driven loops, routing, corrective fallbacks, and hallucination checks.
4. **Measurement & Release Readiness (11):** Finish with `11-rag-evaluation` to benchmark every upstream change systematically before shipping to users.

## Running the Offline Examples

From the repository root, install `langgraph>=1.0.0` in your virtual environment and run any lesson script directly:

```bash
pip install "langgraph>=1.0.0"
python 11-rag-with-langgraph/01-rag-fundamentals/code/01_rag_fundamentals.py
```

Every script under `*/code/01_*.py` includes built-in `assert` checks and prints structured trace output so you can verify state transitions immediately without external credentials.

## Outcomes

After working through all 11 subtopics and exercises, you will have:

- Reusable mental models and architecture blueprints for naive, hybrid, agentic, adaptive, corrective, and self-reflective RAG.
- 11 runnable, self-contained LangGraph reference implementations ready to swap in real LLM providers, embeddings, and vector databases.
- A quantitative evaluation harness to prevent regressions when tuning chunk sizes, retrievers, prompts, or grading thresholds.

## Official Documentation & References

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
- [LangGraph GitHub Repository](https://github.com/langchain-ai/langgraph)
- [LangChain Academy](https://academy.langchain.com/)
- [Corrective Retrieval Augmented Generation (CRAG, arXiv:2401.15884)](https://arxiv.org/abs/2401.15884)
- [Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection (arXiv:2310.11511)](https://arxiv.org/abs/2310.11511)

## Module Navigation

- [Previous: 10-multi-agent-systems](../10-multi-agent-systems/README.md) • [Next: 12-advanced-langgraph](../12-advanced-langgraph/README.md)

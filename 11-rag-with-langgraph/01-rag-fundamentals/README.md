# 01 — RAG Fundamentals

> Part of [11 — RAG with LangGraph](../README.md).

## Overview

This lesson introduces **Retrieval-Augmented Generation (RAG)** and shows why modeling even a minimal RAG pipeline as a **LangGraph `StateGraph`** gives you explicit state management, source traceability, and a clean path to agentic, corrective, and self-reflective workflows.

## Learning Objectives

- Distinguish between the **offline indexing pipeline** and the **online query/generation pipeline**.
- Explain how grounding an LLM with retrieved context reduces hallucinations and keeps answers up to date.
- Build a minimal, typed LangGraph `StateGraph` connecting `retrieve -> augment -> generate -> END` with source citations and safe abstention.
- Identify the failure modes of naive linear RAG that later lessons solve.

## Prerequisites

- Basic Python (type hints, `TypedDict`, dataclasses, dictionaries).
- Familiarity with LangGraph `StateGraph`, `START`, `END`, and node state updates.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Parametric memory vs. non-parametric (external) memory.
- Ingestion, chunking, embedding, indexing, retrieval, augmentation, and generation.
- Typed RAG state schemas (`question`, `documents`, `context`, `answer`, `citations`, `confidence`).
- Grounded prompts, inline citations, and abstention thresholds.
- Why LangGraph outperforms rigid linear chains for production RAG.

## Navigation Table

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section study notes, Mermaid diagrams, APIs, pitfalls, and interview Q&A |
| [code/01_rag_fundamentals.py](./code/01_rag_fundamentals.py) | Runnable offline `StateGraph` RAG example using deterministic TF-IDF cosine retrieval |
| [references.md](./references.md) | Official LangGraph/LangChain RAG documentation and API version notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on the two-phase RAG architecture and state schema design.
2. Run [code/01_rag_fundamentals.py](./code/01_rag_fundamentals.py) and inspect how each node enriches the state dictionary.
4. Review the interview questions and transition to [02 — Document Loaders](../02-document-loaders/README.md).

## Run Command

```bash
python 11-rag-with-langgraph/01-rag-fundamentals/code/01_rag_fundamentals.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add new domain documents and verify citation IDs and abstention behavior on out-of-scope queries.
- **Intermediate:** Enforce a minimum relevance threshold and strict source-filter metadata constraint in the `retrieve` node.
- **Advanced:** Add a `verify_citations` conditional edge that routes ungrounded drafts to a safe fallback response.

Expected outcome: you can build, trace, and test an end-to-end typed RAG graph with deterministic citation grounding.

## Official Documentation

- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)

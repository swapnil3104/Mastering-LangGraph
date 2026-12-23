# 10 — Self-RAG

> Part of [11 — RAG with LangGraph](../README.md).

## Overview

Even when relevant documents are retrieved, a generator can still **hallucinate unsupported claims**, extrapolate beyond the text, or produce an answer that fails to address the user's question. **Self-RAG** (Asai et al., 2023, [arXiv:2310.11511](https://arxiv.org/abs/2310.11511)) adds explicit **self-reflection gates** across the pipeline—checking *retrieval need*, *passage relevance (`ISREL`)*, *answer groundedness / hallucination (`ISSUP`)*, and *answer usefulness (`ISUSE`)*—implemented cleanly as cyclical verification loops in **LangGraph**.

## Learning Objectives

- Translate Self-RAG's four reflection signals (`Retrieve`, `ISREL`, `ISSUP`, `ISUSE`) into modular LangGraph nodes and conditional edges.
- Catch unsupported / hallucinated draft answers and trigger bounded regeneration.
- Distinguish **groundedness** (supported by context) from **usefulness** (actually answers the question).
- Prevent runaway reflection loops with explicit `max_gen_retries` and safe fallback/abstention exits.

## Prerequisites

- Completion of [07 — Agentic RAG](../07-agentic-rag/README.md) and [09 — Corrective RAG](../09-corrective-rag/README.md).
- Understanding of cyclical `StateGraph` loops and `operator.add` trace reducers.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Reflection tokens conceptually adapted to LangGraph graders: `Retrieve`, `ISREL`, `ISSUP`, `ISUSE`.
- Hallucination detection via claim-to-context support verification.
- Answer usefulness checking against the original user question.
- Bounded regeneration retries and graceful abstention.

## Navigation Table

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section study notes grounded in Self-RAG (`arXiv:2310.11511`) with diagrams & interview Q&A |
| [code/01_self_rag.py](./code/01_self_rag.py) | Runnable offline LangGraph Self-RAG pipeline catching hallucinated drafts and retrying safely |
| [references.md](./references.md) | Official LangGraph docs, Self-RAG paper (`arXiv:2310.11511`), and API version notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) studying how each reflection gate maps to a LangGraph conditional edge.
2. Run [code/01_self_rag.py](./code/01_self_rag.py) to observe a simulated hallucinated draft get rejected by `check_supported`, regenerated cleanly, and pass `check_useful`.
4. Finish with [11 — RAG Evaluation](../11-rag-evaluation/README.md).

## Run Command

```bash
python 11-rag-with-langgraph/10-self-rag/code/01_self_rag.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Toggle `simulate_hallucination=True` on an additional query and verify the trace records `generate -> check_supported -> generate -> check_supported -> check_useful`.
- **Intermediate:** Implement a `check_useful` failure path that triggers query rewriting (`rewrite_query -> retrieve`) when an answer is grounded yet fails to answer the actual question.
- **Advanced:** Replace single-score groundedness checking with sentence-by-sentence claim extraction that flags exact unsupported sentences in `state["unsupported_claims"]`.

Expected outcome: you can build self-critiquing RAG workflows that systematically detect and fix hallucinations before users see them.

## Official Documentation

- [Self-RAG Paper (arXiv:2310.11511)](https://arxiv.org/abs/2310.11511)
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)

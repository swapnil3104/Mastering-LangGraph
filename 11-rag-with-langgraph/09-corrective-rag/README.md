# 09 — Corrective RAG (CRAG)

> Part of [11 — RAG with LangGraph](../README.md).

## Overview

Even well-tuned vector retrievers occasionally return irrelevant, outdated, or partially matching passages. **Corrective RAG (CRAG)** (Yan et al., 2024, [arXiv:2401.15884](https://arxiv.org/abs/2401.15884)) adds a lightweight **retrieval evaluator** between retrieval and generation that triages context into **Correct**, **Ambiguous**, or **Incorrect**—triggering **knowledge refinement** (strip-level filtering) and/or **query rewriting + web-search fallback** before the LLM ever drafts an answer.

## Learning Objectives

- Implement CRAG's three-way relevance triage: `correct`, `ambiguous`, and `incorrect`.
- Apply **decompose-then-recompose knowledge refinement** to strip noisy sentences from retained passages.
- Trigger query rewriting and web-search fallback when internal evidence is missing or weak.
- Combine kept internal strips with external fallback evidence safely inside a LangGraph `StateGraph`.

## Prerequisites

- Completion of [07 — Agentic RAG](../07-agentic-rag/README.md) and [08 — Adaptive RAG](../08-adaptive-rag/README.md).
- Understanding of conditional edges and document grading.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Retrieval Evaluator grading individual chunks (`relevant`, `ambiguous`, `irrelevant`).
- Three-way action trigger: `correct` (refine only), `ambiguous` (refine + web augment), `incorrect` (discard + rewrite + web search).
- Decompose-then-recompose knowledge refinement (removing distractor sentences).
- Query transformation optimized for external web search.

## Navigation Table

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section study notes grounded in CRAG (`arXiv:2401.15884`) with diagrams & interview Q&A |
| [code/01_corrective_rag.py](./code/01_corrective_rag.py) | Runnable offline LangGraph CRAG pipeline with 3-way triage, strip refinement, and web fallback |
| [references.md](./references.md) | Official LangGraph docs, CRAG paper (`arXiv:2401.15884`), and API version notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on the three-way CRAG decision matrix and decompose-then-recompose refinement.
2. Run [code/01_corrective_rag.py](./code/01_corrective_rag.py) on three queries exercising `correct`, `ambiguous`, and `incorrect` verdicts.
4. Move to [10 — Self-RAG](../10-self-rag/README.md).

## Run Command

```bash
python 11-rag-with-langgraph/09-corrective-rag/code/01_corrective_rag.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add an internal doc containing 1 relevant sentence mixed with 2 irrelevant sentences and assert refinement removes the distractors.
- **Intermediate:** Add configurable upper/lower confidence thresholds (`tau_high`, `tau_low`) on `CRAGState` and test how shifting them flips a query from `ambiguous` to `correct` or `incorrect`.
- **Advanced:** Add a post-web-search grading step so low-quality web snippets are also discarded, routing to safe abstention when both internal and web sources fail.

Expected outcome: you can implement paper-faithful Corrective RAG workflows that defend generation against bad retrieval.

## Official Documentation

- [CRAG Paper (arXiv:2401.15884)](https://arxiv.org/abs/2401.15884)
- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)

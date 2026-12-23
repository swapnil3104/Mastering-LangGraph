# 08 — Adaptive RAG

> Part of [11 — RAG with LangGraph](../README.md).

## Overview

Not every query deserves the same retrieval pipeline. A simple conceptual question wastes latency in a web search; an exact SKU lookup needs keyword/structured lookup; a breaking-news query requires live search; a complex comparison benefits from multi-step retrieval. **Adaptive RAG** classifies incoming query intent and complexity upfront and routes each request to the *right* execution path in a **LangGraph `StateGraph`**.

## Learning Objectives

- Classify incoming queries by domain, freshness need, and complexity.
- Implement dynamic multi-branch routing across `direct`, `vectorstore`, `keyword`, and `web_search` paths.
- Handle low-confidence classifications safely with a deterministic fallback route.
- Measure cost/latency savings gained by avoiding heavy retrieval on simple queries.

## Prerequisites

- Completion of [06 — Retrieval Workflows](../06-retrieval-workflows/README.md) and [07 — Agentic RAG](../07-agentic-rag/README.md).
- Comfort with LangGraph `add_conditional_edges` and typed state schemas.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Query analysis and intent routing (no-retrieval, single-step vector, keyword/exact, live web).
- Confidence-scored classifiers and safe fallback routing.
- Heterogeneous data sources behind a unified post-retrieval synthesis node.
- Latency/cost optimization through adaptive complexity allocation.

## Navigation Table

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section study notes on Adaptive RAG routing, classifiers, trade-offs, and interview Q&A |
| [code/01_adaptive_rag.py](./code/01_adaptive_rag.py) | Runnable offline LangGraph Adaptive RAG router spanning direct, vector, keyword, and web paths |
| [references.md](./references.md) | Official LangGraph/LangChain docs and API version notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) reviewing the routing matrix and fallback rules.
2. Run [code/01_adaptive_rag.py](./code/01_adaptive_rag.py) and inspect which branch each query type takes.
4. Continue to [09 — Corrective RAG](../09-corrective-rag/README.md).

## Run Command

```bash
python 11-rag-with-langgraph/08-adaptive-rag/code/01_adaptive_rag.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add two new test queries per route and assert the expected `route` and `source_used` fields.
- **Intermediate:** Add a `confidence: float` field to the router output; when `confidence < 0.6`, route to a hybrid fallback (`vectorstore` + `keyword`).
- **Advanced:** Add a `decompose_multi_hop` route for compound questions containing `"compare"` or `"and also"` that merges results from two sub-queries before generation.

Expected outcome: you can build fast, cost-aware Adaptive RAG graphs tailored to diverse query workloads.

## Official Documentation

- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)

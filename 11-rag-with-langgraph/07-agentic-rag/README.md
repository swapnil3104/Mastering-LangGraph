# 07 — Agentic RAG

> Part of [11 — RAG with LangGraph](../README.md).

## Overview

Unlike naive RAG—which always retrieves once unconditionally before generating—**Agentic RAG** gives the workflow agency over *whether* to retrieve, *what* query to pass, *whether* retrieved context suffices, and *when* to rewrite and search again. This lesson follows the official LangGraph Agentic RAG pattern using explicit **retrieve-or-respond**, **document grading**, **query rewriting**, and **bounded loop** controls.

## Learning Objectives

- Model retrieval as a callable tool/action inside a cyclical LangGraph `StateGraph`.
- Distinguish direct-response queries from knowledge-base retrieval queries.
- Implement relevance grading + query rewriting loops guarded by a hard `max_rewrites` budget.
- Compare custom `StateGraph` agentic RAG against `langchain.agents.create_agent` with retrieval tools.

## Prerequisites

- Completion of [06 — Retrieval Workflows](../06-retrieval-workflows/README.md).
- Comfort with LangGraph conditional edges and cyclical graphs.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Retrieve-or-respond gating.
- Retrieval as a tool inside a state machine.
- Post-retrieval relevance grading.
- Query rewriting for ambiguous or terse questions.
- Bounded retries (`max_rewrites`) preventing infinite agent loops.

## Navigation Table

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section study notes on Agentic RAG loops, grading, tool design, and interview Q&A |
| [code/01_agentic_rag.py](./code/01_agentic_rag.py) | Runnable offline LangGraph Agentic RAG loop with retrieve-or-respond, grading, and query rewriting |
| [references.md](./references.md) | Official LangGraph Agentic RAG documentation and API version notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) studying the Agentic RAG Mermaid diagram and loop-termination invariants.
2. Run [code/01_agentic_rag.py](./code/01_agentic_rag.py) across a chitchat/direct query, a first-try KB query, and a vague query that triggers query rewriting.
4. Continue to [08 — Adaptive RAG](../08-adaptive-rag/README.md).

## Run Command

```bash
python 11-rag-with-langgraph/07-agentic-rag/code/01_agentic_rag.py
```

## Exercises Overview & Expected Outcomes

- **Beginner:** Add a new vague alias term to the offline rewriter and confirm the trace shows `retrieve -> grade_docs -> rewrite_query -> retrieve -> generate`.
- **Intermediate:** Enforce `max_rewrites=2` on an unanswerable query and route to a safe abstention node instead of looping forever.
- **Advanced:** Add a second tool (`search_changelog`) and let the `agent_decide` node choose which retrieval tool to invoke based on question intent.

Expected outcome: you can build cyclical, tool-driven Agentic RAG graphs with guaranteed termination and clear execution traces.

## Official Documentation

- [LangGraph Agentic RAG Tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangChain RAG Documentation](https://docs.langchain.com/oss/python/langchain/rag)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)

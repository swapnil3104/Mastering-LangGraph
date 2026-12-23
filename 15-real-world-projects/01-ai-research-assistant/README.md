# 01 — AI Research Assistant

> Part of [15 — Real-World Projects](../README.md).

## Overview

A production-style **AI Research Assistant** built with LangGraph that decomposes an open-ended question into targeted sub-queries, fans out parallel searches across heterogeneous sources (academic papers, technical docs, and industry news) via `Send`, deduplicates and ranks evidence by credibility, synthesizes a cited report, and runs a bounded grounding-verification loop before returning the final answer.

## Learning Objectives

- Design a map-reduce research state schema with `Annotated[list[...], operator.add]` reducers safe for concurrent `Send` branches.
- Implement deterministic query decomposition, evidence deduplication, and source-credibility scoring.
- Add a self-correction grounding check loop with strict retry bounds (`max_revisions`) so low-citation drafts trigger targeted revision.
- Apply `RetryPolicy` on search worker nodes and thread checkpointing via `InMemorySaver`.

## Prerequisites

- Familiarity with `StateGraph`, `START`/`END`, `TypedDict` reducers, conditional edges, and `Send`.
- Python 3.10+ and `langgraph>=1.0.0` (only needed to execute the script; no API keys or internet access required).

## Concepts & Patterns Used

- **Orchestrator–Worker (Map-Reduce):** `decompose_query` → dynamic `Send("search_source", ...)` fan-out → `rank_and_dedupe`.
- **Evaluator–Optimizer Loop:** `synthesize_report` → `verify_grounding` → conditional retry back to `synthesize_report` up to `max_revisions`.
- **Provenance Tracking:** Every factual bullet retains a structured source ID (`[S1]`, `[S2]`, ...) mapped to URL, source type, and credibility score.
- **Fault Tolerance:** `RetryPolicy` configuration for transient search failures and `InMemorySaver` for run inspection and replay.

## Project Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Full architecture blueprint, Mermaid diagram, state schema, production notes, and interview Q&A |
| [code/01_ai_research_assistant.py](./code/01_ai_research_assistant.py) | Offline-runnable capstone implementation with deterministic mock sources and `assert` tests |
| [references.md](./references.md) | Curated official LangGraph docs, API references, and v1 migration notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to understand the state schema, reducer semantics, and verification loop.
2. Inspect [code/01_ai_research_assistant.py](./code/01_ai_research_assistant.py) from `ResearchState` through graph compilation and `main()`.
3. Run the script locally and inspect the printed report, citations, and checkpointed state.
4. Extend the mock source corpus with conflicting claims or swap the deterministic search function for a real retriever.

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 15-real-world-projects/01-ai-research-assistant/code/01_ai_research_assistant.py
```

## Expected Outcomes

- Produces a structured Markdown brief with inline citations (`[S1]`, `[S2]`, ...), a confidence/grounding score, and a deduplicated bibliography.
- Demonstrates how an intentionally ungrounded first draft fails `verify_grounding` and passes after one targeted revision cycle.
- All built-in `assert` checks pass offline with zero external dependencies beyond `langgraph`.

## Official Documentation

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Use the Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

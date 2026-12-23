# 04 — Agentic RAG Chatbot

> Part of [15 — Real-World Projects](../README.md).

## Overview

A **Corrective & Self-Reflective Agentic RAG Chatbot (CRAG + Self-RAG)** built with LangGraph. Instead of blindly stuffing top-k chunks into a prompt, it triages whether retrieval is needed, runs hybrid lexical/semantic retrieval (mock BM25 + keyword vectors), grades every retrieved chunk for relevance, rewrites weak queries in a bounded loop, falls back to mock web search when internal docs fall short, generates a cited answer, and verifies both **groundedness** (anti-hallucination) and **answer usefulness** before responding.

## Learning Objectives

- Implement a complete CRAG + Self-RAG state machine with explicit grading, rewriting, and fallback nodes.
- Prevent infinite rewrite/regeneration loops with separate `rewrite_count` and `generation_attempts` budgets.
- Track document provenance (`[DOC-1]`, `[WEB-1]`) end-to-end so hallucination checks remain auditable.
- Combine multi-turn conversation memory (`thread_id`) with per-turn ephemeral RAG state reset.

## Prerequisites

- Familiarity with `StateGraph`, `Command`, conditional loops, and RAG concepts (retrieval, relevance grading, groundedness).
- Python 3.10+ and `langgraph>=1.0.0` (only needed to run the script; no API keys or network required).

## Concepts & Patterns Used

- **Query Triage:** Skip retrieval for simple greetings/meta questions to cut latency and cost.
- **Hybrid Retrieval (Mock):** Combines exact token overlap (BM25-style) with concept alias matching (semantic-style).
- **Corrective RAG (CRAG):** Grade retrieved chunks; if relevant coverage is low, rewrite the query and retry before falling back to web search.
- **Self-RAG Reflection:** Check generated draft against retrieved chunks for unsupported statements and question relevance.
- **Clean Multi-Turn State:** Reset per-turn retrieval flags (`documents`, `grade_summary`, `hallucination_ok`) on each new user question.

## Project Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Full CRAG + Self-RAG blueprint, Mermaid diagram, production tuning notes, and interview Q&A |
| [code/01_agentic_rag_chatbot.py](./code/01_agentic_rag_chatbot.py) | Offline-runnable CRAG + Self-RAG chatbot exercising rewrite, web fallback, and hallucination retry |
| [references.md](./references.md) | Curated official LangGraph Agentic RAG docs and v1 migration notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to trace all three decision gates: triage, relevance grading, and hallucination/usefulness reflection.
2. Inspect [code/01_agentic_rag_chatbot.py](./code/01_agentic_rag_chatbot.py) and follow all three test scenarios.
3. Run the script locally and experiment with adjusting relevance thresholds.

## Run Command

```bash
pip install "langgraph>=1.0.0"
python 15-real-world-projects/04-agentic-rag-chatbot/code/01_agentic_rag_chatbot.py
```

## Expected Outcomes

- Direct-answers greetings without hitting the retriever.
- Rewrites a vague phrasing query (`"pause graph human ok"`) to retrieve authoritative internal checkpoint/interrupt docs and pass groundedness checks.
- Falls back to mock web search when internal docs lack coverage and cites `[WEB-...]` transparently.

## Official Documentation

- [Agentic RAG](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Workflows and Agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph API Reference](https://reference.langchain.com/python/langgraph/)

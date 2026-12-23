# 04 — Context Management

> Part of [12 — Advanced LangGraph](../README.md).

## Overview

Long-running agents accumulate messages, retrieved documents, and tool outputs quickly. Unbounded growth blows past LLM context windows, increases latency and cost, and degrades reasoning quality ("lost in the middle"). **Context management** keeps model inputs sharp and bounded by combining **sliding windows**, **token/character budgeting**, **rolling summarization**, **message compaction**, and **context isolation** inside graph state.

## Learning Objectives

- Distinguish **durable full history** (checkpointed audit log) from **ephemeral working context** sent to a model.
- Implement deterministic **sliding-window trimming** and **token-budget packing** without breaking tool-call/result pairs.
- Build a **rolling summarization** node that compresses older turns and replaces them safely (including via `Overwrite`).
- Isolate noisy intermediate research inside subgraph/private state keys before returning concise facts.

## Prerequisites

- Familiarity with `StateGraph`, reducers, and `Overwrite` concepts.
- Understanding of how state grows across cyclic agent loops ([01 — Runtime and Execution](../01-runtime-and-execution/README.md)).

## Concepts Covered

- Sliding-window trimming vs. token-budget allocation
- Rolling summarization & compaction thresholds
- Preserving system instructions and paired tool messages
- Separating `raw_history` (audit) from `working_context` (prompt)
- Context isolation via dedicated scratchpad/subgraph scopes

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Deep-dive notes on context budgeting, trimming, rolling summarization, Mermaid diagrams, and interview Q&As |
| [code/01_context_management.py](./code/01_context_management.py) | Runnable offline demo combining token budgeting, rolling summarization, `Overwrite` compaction, and audit preservation |
| [references.md](./references.md) | Curated official docs and LangGraph `>=1.0.0` vs. deprecated context-management notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) to compare trimming, summarization, and isolation strategies.
2. Run the offline example:
   ```bash
   python code/01_context_management.py
   ```
3. Verify how `working_messages` stays strictly within the token budget while `summary` and `audit_count` preserve full continuity.
4. Review [references.md](./references.md) for current LangGraph APIs.

## Expected Outcomes

After completing this topic, you can engineer LangGraph loops that run indefinitely within fixed token budgets while preserving essential instructions, facts, and audit trails.

## Official Documentation

- [Use Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

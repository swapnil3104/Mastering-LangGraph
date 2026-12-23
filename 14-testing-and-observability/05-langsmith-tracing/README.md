# 05 — LangSmith Tracing

> Part of [14 — Testing & Observability](../README.md).

## Overview

When a LangGraph agent produces an unexpected answer or runs slowly in staging or production, plain log lines cannot reconstruct nested node calls, prompt payloads, tool invocations, or token counts. **LangSmith tracing** captures every graph execution as a structured hierarchical **run tree** with inputs, outputs, latency, tokens, errors, tags, and metadata—giving engineers full visibility across every super-step.

## Learning Objectives

- Configure current LangSmith environment variables (`LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `LANGSMITH_ENDPOINT`).
- Propagate `run_name`, `tags`, and `metadata` cleanly across child nodes via `RunnableConfig`.
- Wrap non-LangChain Python helpers in `@traceable` so custom logic appears as spans in the same trace tree.
- Inspect and test span capture offline using `BaseCallbackHandler` without requiring network access.
- Avoid leaking secrets or PII into production traces via sanitization and redaction hooks.

## Prerequisites

- Familiarity with `StateGraph`, `RunnableConfig`, and callback handlers (`BaseCallbackHandler`).
- Basic understanding of distributed tracing concepts (traces, spans, parent/child run IDs, tags).

## Concepts Covered

- Current `LANGSMITH_*` environment configuration vs. legacy `LANGCHAIN_*` variables
- Run trees, parent/child spans, and LangGraph node-to-span mapping
- Custom instrumentation with `@traceable` and `get_current_run_tree`
- Filtering and cost attribution using `tags` and `metadata`
- Offline callback-based trace verification for CI tests
- Trace privacy, PII masking, and sampling controls

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Detailed 19-section guide covering LangSmith run trees, `@traceable`, tags, and privacy |
| [code/01_langsmith_tracing.py](./code/01_langsmith_tracing.py) | Runnable offline callback trace collector and `LANGSMITH_*` config demo |
| [references.md](./references.md) | Official LangSmith observability docs and Current vs Deprecated env-var migration table |

## Recommended Learning Sequence

1. Read [notes.md](./notes.md) to learn how LangGraph integrates with LangSmith's callback/run-tree model.
2. Run [code/01_langsmith_tracing.py](./code/01_langsmith_tracing.py) offline to inspect captured node spans, tags, and metadata.
3. Review [references.md](./references.md) to confirm your environment uses `LANGSMITH_TRACING` and `LANGSMITH_API_KEY`.

## Running the Example

```bash
python 14-testing-and-observability/05-langsmith-tracing/code/01_langsmith_tracing.py
```

Or run with `pytest`:

```bash
pytest 14-testing-and-observability/05-langsmith-tracing/code/01_langsmith_tracing.py
```

## Expected Outcomes

- You can instrument LangGraph workflows and custom Python functions with structured, filterable, privacy-safe traces ready for LangSmith.

## Official Documentation

- [LangSmith Observability](https://docs.langchain.com/oss/python/langsmith/observability)
- [LangSmith Home](https://docs.langchain.com/langsmith/home)
- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

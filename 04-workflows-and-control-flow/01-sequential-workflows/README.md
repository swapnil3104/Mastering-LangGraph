# 01 — Sequential Workflows

> Part of [04 — Workflows & Control Flow](../README.md).

## Overview

Sequential workflows are the foundational building block of LangGraph: an ordered chain of nodes where the state produced by step *N* becomes the input to step *N + 1*. Even in sophisticated agentic systems, most sub-pipelines—document ingestion, preprocessing, validation, post-formatting, and output projection—are strictly linear. Mastering sequential graphs teaches you the core mechanics of `StateGraph`, `START`, `END`, partial state updates, `input_schema`/`output_schema` boundaries, and `add_sequence`.

## Learning Objectives

- Build and compile a deterministic linear pipeline using `StateGraph`, `START`, `END`, and `add_edge`.
- Simplify consecutive node chains using the `add_sequence` helper (LangGraph v1.0).
- Enforce clean API boundaries with `input_schema` and `output_schema` while keeping internal scratchpad fields private.
- Predict exact superstep execution order and understand how partial dictionary updates merge into state.
- Use `stream()` and `invoke()` to observe intermediate state transitions across every step.

## Prerequisites

- Completion of [03 — Graph Construction](../../03-graph-construction/README.md) (defining `TypedDict` state and compiling a basic graph).
- Familiarity with Python `TypedDict`, type hints, and dictionary unpacking.
- `langgraph>=1.0.0` installed locally to execute the runnable script.

## Concepts Covered

- Linear DAG topology and Pregel superstep execution
- `START` and `END` virtual sentinel nodes
- Partial state updates vs full state mutation
- `add_edge` vs `add_sequence`
- Schema separation: `state_schema`, `input_schema`, and `output_schema`
- Deterministic preprocessing, enrichment, and formatting pipelines

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Comprehensive 19-section guide covering internals, Mermaid diagrams, APIs, examples, pitfalls, and interview Q&A |
| [code/01_sequential_workflows.py](./code/01_sequential_workflows.py) | Runnable offline zero-API-key example: text normalization, analysis, and report formatting with `input_schema`/`output_schema` and `add_sequence` |
| [references.md](./references.md) | Curated official LangGraph docs, API references, and v1.0 API notes |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) sections 1–7 to understand sequential execution inside the Pregel runtime and schema boundaries.
2. Inspect and run [code/01_sequential_workflows.py](./code/01_sequential_workflows.py) to compare explicit `add_edge` chaining with `add_sequence`.
4. Review the interview questions in [notes.md](./notes.md) and bookmark key links from [references.md](./references.md).

## Running the Example

```bash
python code/01_sequential_workflows.py
```

Or from the repository root:

```bash
python 04-workflows-and-control-flow/01-sequential-workflows/code/01_sequential_workflows.py
```

## Exercises Overview & Expected Outcomes

The exercises in `exercises/` *(omitted in current layout)* guide you from adding a new sequential stage (Beginner), to separating public vs private schemas with streaming step traces (Intermediate), to building a resilient multi-stage data-sanitization pipeline with structured audit logs and validation invariants (Advanced).

## Official Documentation Links

- [LangGraph Graph API — Use Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Graph API — Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Workflows and Agents Guide](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)

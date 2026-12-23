# 05 — Multiple Tools

> Part of [06 — Tools & Tool Calling](../README.md).

## Overview

Most real assistants expose **multiple tools** at once—combining search, database queries, calculators, calendars, and notifications. As your toolkit grows from 1 tool to 10+, two core challenges appear: **tool disambiguation** (helping the LLM pick the exact right tool) and **parallel vs sequential execution** (running independent calls together while chaining dependent calls cleanly). This lesson teaches how to structure, name, coordinate, and aggregate multi-tool workflows.

## Learning Objectives

- Design distinct, non-overlapping tool names and docstrings for high selection accuracy.
- Execute independent multi-tool requests in parallel via `ToolNode` and correlate every `ToolMessage` by `tool_call_id`.
- Combine parallel fan-out with sequential follow-up synthesis in one LangGraph workflow.
- Enforce `parallel_tool_calls=False` concepts when sequential ordering or side-effect safety matters.

## Prerequisites

- [03 — ToolNode](../03-tool-node/README.md).
- [04 — Tool-Calling Workflow](../04-tool-calling-workflow/README.md).

## Concepts Covered

- Parallel fan-out vs sequential chaining.
- Tool naming conventions (`domain_verb_noun` namespacing).
- Eliminating semantic overlap between similar tools.
- Aggregating multiple `ToolMessage`s into one grounded response.
- Token budget impact of binding many tools simultaneously.

## Lesson Contents

| Path | Description |
| :--- | :--- |
| [notes.md](./notes.md) | Complete 19-section technical guide to orchestrating multiple tools |
| [code/01_multiple_tools.py](./code/01_multiple_tools.py) | Runnable offline multi-tool trip-briefing workflow with parallel fan-out and result aggregation |
| [references.md](./references.md) | Official docs and current vs deprecated API guide |

## Practical Learning Sequence

1. Read [notes.md](./notes.md) focusing on naming, overlap avoidance, and parallel vs sequential trade-offs.
2. Run [01_multiple_tools.py](./code/01_multiple_tools.py).
4. Move on to [06 — Dynamic Tool Selection](../06-dynamic-tool-selection/README.md).

## Running the Example

```powershell
python 06-tools-and-tool-calling/05-multiple-tools/code/01_multiple_tools.py
```

> Runs completely offline without API keys. Requires `langgraph>=1.0.0` and `langchain>=1.0.0`.

## Exercises Overview & Expected Outcomes

- **Beginner:** Add a fourth tool (`get_local_events`) to the parallel fan-out and include it in the aggregated briefing.
- **Intermediate:** Refactor two overlapping tools into clearly namespaced, mutually exclusive tools with boundary notes in their docstrings.
- **Advanced:** Build a hybrid 2-round workflow: Round 1 fetches 3 independent data points in parallel; Round 2 calls a dependent budget-calculator tool using Round 1 results.

## Official Documentation

- [LangChain Tools Guide](https://docs.langchain.com/oss/python/langchain/tools)
- [LangGraph Graph API Guide](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [LangGraph Python API Reference](https://reference.langchain.com/python/langgraph/)
